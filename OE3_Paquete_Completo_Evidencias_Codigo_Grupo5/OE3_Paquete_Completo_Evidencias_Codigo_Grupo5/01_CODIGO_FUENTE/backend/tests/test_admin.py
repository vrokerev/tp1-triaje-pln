"""HU-04: HTTP y transacciones contra PostgreSQL real, esquema propio por caso."""

import hashlib
import secrets
import shutil
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, func, select, text
from sqlalchemy.orm import Session

from app.auth.models import AuthSession
from app.auth.security import hash_password, verify_password
from app.core.config import PROJECT_ROOT, load_settings
from app.database import build_engine
from app.demo_accounts import DEMO_ACCOUNTS
from app.demo_credentials import prepare_private_accounts, read_private_accounts
from app.main import create_app
from app.models import AuditLog, User

pytestmark = pytest.mark.integration
ORIGIN = "http://127.0.0.1:5173"


@pytest.fixture
def env():
    settings = load_settings()
    admin = build_engine(settings)
    schema = "tp1_test_" + uuid4().hex
    with admin.begin() as conn:
        conn.execute(text(f'CREATE SCHEMA "{schema}"'))
    engine = create_engine(
        settings.database_url.get_secret_value(),
        hide_parameters=True,
        connect_args={"options": f"-csearch_path={schema}"},
    )
    with engine.begin() as conn:
        config = Config(str(PROJECT_ROOT / "backend/alembic.ini"))
        config.attributes["connection"] = conn
        command.upgrade(config, "head")
    app = create_app(settings)
    app.state.engine = engine
    accounts = {}
    for role in ("ADMIN", "SUPERVISOR", "VERIFIER"):
        password = secrets.token_urlsafe(24)
        email = role.lower() + "@example.invalid"
        with Session(engine) as session:
            user = User(email=email, role=role, password_hash=hash_password(password), is_demo=True)
            session.add(user)
            session.flush()
            accounts[role] = {"id": str(user.id), "email": email, "password": password}
            session.commit()
    try:
        yield engine, app, accounts
    finally:
        engine.dispose()
        with admin.begin() as conn:
            conn.execute(text(f'DROP SCHEMA "{schema}" CASCADE'))
        admin.dispose()


def authenticated(env, role="ADMIN"):
    client = TestClient(env[1], headers={"Origin": ORIGIN})
    record = env[2][role]
    response = client.post("/api/v1/auth/login", json={k: record[k] for k in ("email", "password")})
    assert response.status_code == 200
    return client


def change(client, env, role="SUPERVISOR", target="VERIFIER", **extra):
    return client.patch(f"/api/v1/users/{env[2][target]['id']}/role", json={"role": role, **extra})


@pytest.mark.parametrize("role,expected", [(None, 401), ("VERIFIER", 403), ("SUPERVISOR", 403)])
def test_list_change_and_history_require_admin(env, role, expected):
    with (
        authenticated(env, role) if role else TestClient(env[1], headers={"Origin": ORIGIN})
    ) as client:
        assert client.get("/api/v1/users").status_code == expected
        assert client.get("/api/v1/users/role-history").status_code == expected
        assert change(client, env).status_code == expected
    with Session(env[0]) as session:
        assert session.get(User, env[2]["VERIFIER"]["id"]).role == "VERIFIER"
        assert session.scalar(select(func.count(AuditLog.id))) == (1 if role else 0)


def test_real_list_has_current_roles_states_and_safe_identifiers(env):
    with authenticated(env) as client:
        response = client.get("/api/v1/users")
        assert response.status_code == 200
        rows = response.json()
        assert len(rows) == 3
        assert {row["role"] for row in rows} == {"ADMIN", "VERIFIER", "SUPERVISOR"}
        assert all(
            set(row) == {"id", "email", "role", "role_label", "is_active", "is_demo"}
            for row in rows
        )
        assert "password" not in response.text and "argon2" not in response.text


@pytest.mark.parametrize("role", ["SUPERVISOR", "ADMIN", "VERIFIER"])
def test_allowed_role_persists_and_is_audited_atomically(env, role):
    with authenticated(env) as client:
        # Para probar también la asignación a VERIFIER, comenzar en SUPERVISOR.
        if role == "VERIFIER":
            assert change(client, env).status_code == 200
        response = change(client, env, role=role)
        assert response.status_code == 200
        assert response.json()["changed"] is True
        history = client.get(
            "/api/v1/users/role-history", params={"user_id": env[2]["VERIFIER"]["id"]}
        ).json()
        assert history[0]["actor_id"] == env[2]["ADMIN"]["id"]
        assert history[0]["user_id"] == env[2]["VERIFIER"]["id"]
        assert history[0]["new_role"] == role
        assert history[0]["old_role"] == ("SUPERVISOR" if role == "VERIFIER" else "VERIFIER")
        assert "+00:00" in history[0]["created_at"]
    # Otra conexión/sesión recupera el valor ya confirmado en PostgreSQL.
    with Session(env[0]) as session:
        assert session.get(User, env[2]["VERIFIER"]["id"]).role == role


@pytest.mark.parametrize(
    "payload", [{"role": "ROOT"}, {"role": "admin"}, {}, {"role": "ADMIN", "is_active": False}]
)
def test_unknown_or_invalid_role_rejected_without_changes(env, payload):
    with authenticated(env) as client:
        result = client.patch(f"/api/v1/users/{env[2]['VERIFIER']['id']}/role", json=payload)
        assert result.status_code == 422
        assert client.get("/api/v1/users/role-history").json() == []
    with Session(env[0]) as session:
        assert session.get(User, env[2]["VERIFIER"]["id"]).role == "VERIFIER"


def test_duplicate_request_does_not_duplicate_audit_and_stale_change_conflicts(env):
    with authenticated(env) as client:
        assert change(client, env, expected_role="VERIFIER").json()["changed"] is True
        assert change(client, env, expected_role="VERIFIER").json()["changed"] is False
        assert change(client, env, role="ADMIN", expected_role="VERIFIER").status_code == 409
        assert len(client.get("/api/v1/users/role-history").json()) == 1


def test_existing_session_observes_new_permissions_next_request(env):
    with authenticated(env, "VERIFIER") as user, authenticated(env) as admin:
        assert user.get("/api/v1/access/VERIFIER").status_code == 200
        assert change(admin, env).status_code == 200
        assert user.get("/api/v1/access/VERIFIER").status_code == 403
        assert user.get("/api/v1/access/SUPERVISOR").status_code == 200
        assert user.get("/api/v1/auth/me").json()["role"] == "SUPERVISOR"
        assert change(admin, env, role="ADMIN").status_code == 200
        assert user.get("/api/v1/users").status_code == 200
        assert change(admin, env, role="VERIFIER").status_code == 200
        assert user.get("/api/v1/users").status_code == 403


def test_last_active_admin_cannot_be_demoted_even_with_inactive_admin(env):
    with Session(env[0]) as session:
        session.add(
            User(
                email="inactive@example.invalid",
                role="ADMIN",
                is_active=False,
                password_hash=hash_password(secrets.token_urlsafe(24)),
            )
        )
        session.commit()
    with authenticated(env) as admin:
        assert change(admin, env, target="ADMIN", role="VERIFIER").status_code == 409
        assert admin.get("/api/v1/users/role-history").json() == []


def test_self_demotion_with_second_admin_removes_admin_access_immediately(env):
    with authenticated(env) as admin:
        assert change(admin, env, role="ADMIN").status_code == 200
        assert change(admin, env, target="ADMIN", role="SUPERVISOR").status_code == 200
        assert admin.get("/api/v1/users").status_code == 403
        assert change(admin, env, role="ADMIN").status_code == 403


def test_concurrent_demotions_cannot_remove_all_admins(env):
    with authenticated(env) as admin:
        assert change(admin, env, role="ADMIN").status_code == 200

    def demote(target):
        with authenticated(env, target) as client:
            return change(client, env, target=target, role="SUPERVISOR").status_code

    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(demote, ["ADMIN", "VERIFIER"]))
    assert sorted(results) == [200, 409]
    with Session(env[0]) as session:
        assert (
            session.scalar(
                select(func.count(User.id)).where(User.role == "ADMIN", User.is_active.is_(True))
            )
            == 1
        )


def test_database_audit_failure_rolls_back_role(env):
    with env[0].begin() as conn:
        conn.execute(
            text(
                "ALTER TABLE audit_logs ADD CONSTRAINT test_fail_audit CHECK (action <> 'USER_ROLE_CHANGED')"
            )
        )
    with authenticated(env) as client:
        assert change(client, env).status_code == 503
        assert client.get("/api/v1/users/role-history").json() == []
    with Session(env[0]) as session:
        assert session.get(User, env[2]["VERIFIER"]["id"]).role == "VERIFIER"


def test_missing_user_and_cross_origin_change_rejected(env):
    with authenticated(env) as client:
        assert (
            client.patch(f"/api/v1/users/{uuid4()}/role", json={"role": "ADMIN"}).status_code == 404
        )
        assert (
            client.patch(
                f"/api/v1/users/{env[2]['VERIFIER']['id']}/role",
                json={"role": "ADMIN"},
                headers={"Origin": "https://untrusted.invalid"},
            ).status_code
            == 403
        )


def test_preexisting_supervision_links_are_preserved(env):
    with Session(env[0]) as session:
        session.get(User, env[2]["VERIFIER"]["id"]).supervisor_id = env[2]["SUPERVISOR"]["id"]
        session.commit()
    with authenticated(env) as client:
        assert change(client, env, role="ADMIN").status_code == 409
        assert change(client, env, target="SUPERVISOR", role="VERIFIER").status_code == 409
        assert client.get("/api/v1/users/role-history").json() == []


@pytest.fixture
def private_directory():
    directory = PROJECT_ROOT / ".local" / ("credentials-test-" + uuid4().hex)
    yield directory
    # Solo el directorio efímero generado por esta fixture, nunca docs/local.
    if directory.exists():
        assert directory.parent == PROJECT_ROOT / ".local"
        assert directory.name.startswith("credentials-test-")
        shutil.rmtree(directory)


def test_private_demo_creation_idempotence_hashing_and_no_session_revocation(
    env, private_directory
):
    statuses, path = prepare_private_accounts(env[0], private_directory)
    assert len(statuses) == 3 and all(item["changed"] for item in statuses)
    accounts = read_private_accounts(path)
    before = hashlib.sha256(path.read_bytes()).hexdigest()
    with Session(env[0]) as session:
        users = list(session.scalars(select(User).where(User.email.in_(DEMO_ACCOUNTS.values()))))
        hashes = {u.email: u.password_hash for u in users}
        assert all(u.password_hash.startswith("$argon2id$") for u in users)
        assert all(len(accounts[u.email]["contraseña"]) >= 16 for u in users)
        assert all(verify_password(u.password_hash, accounts[u.email]["contraseña"]) for u in users)
        session.add(
            AuthSession(
                user_id=users[0].id,
                token_hash=secrets.token_hex(32),
                expires_at=datetime.now(UTC) + timedelta(hours=1),
            )
        )
        session.commit()
    statuses, _ = prepare_private_accounts(env[0], private_directory)
    assert not any(item["changed"] for item in statuses)
    assert hashlib.sha256(path.read_bytes()).hexdigest() == before
    with Session(env[0]) as session:
        assert all(
            hashes[u.email] == u.password_hash
            for u in session.scalars(select(User).where(User.email.in_(DEMO_ACCOUNTS.values())))
        )
        assert (
            session.scalar(
                select(func.count(AuthSession.id)).where(AuthSession.revoked_at.is_(None))
            )
            == 1
        )


def test_private_demo_conflict_never_overwrites_non_demo(env, private_directory):
    with Session(env[0]) as session:
        user = User(
            email=DEMO_ACCOUNTS["ADMIN"],
            role="VERIFIER",
            is_demo=False,
            password_hash=hash_password(secrets.token_urlsafe(24)),
        )
        session.add(user)
        session.commit()
    with pytest.raises(ValueError, match="no-demo"):
        prepare_private_accounts(env[0], private_directory)
    assert not list(private_directory.glob("*.txt"))
    with Session(env[0]) as session:
        assert session.scalar(select(func.count(User.id))) == 4
        assert (
            session.scalar(select(User).where(User.email == DEMO_ACCOUNTS["ADMIN"])).role
            == "VERIFIER"
        )


def test_private_demo_repair_and_lost_file_revoke_only_changed_demo_sessions(
    env, private_directory
):
    _, path = prepare_private_accounts(env[0], private_directory)
    with Session(env[0]) as session:
        user = session.scalar(select(User).where(User.email == DEMO_ACCOUNTS["VERIFIER"]))
        user.role, user.is_active = "SUPERVISOR", False
        session.add(
            AuthSession(
                user_id=user.id,
                token_hash=secrets.token_hex(32),
                expires_at=datetime.now(UTC) + timedelta(hours=1),
            )
        )
        session.commit()
    statuses, _ = prepare_private_accounts(env[0], private_directory)
    assert [item["role"] for item in statuses if item["changed"]] == ["VERIFIER"]
    with Session(env[0]) as session:
        user = session.scalar(select(User).where(User.email == DEMO_ACCOUNTS["VERIFIER"]))
        assert user.role == "VERIFIER" and user.is_active
        assert (
            session.scalar(
                select(func.count(AuthSession.id)).where(AuthSession.revoked_at.is_not(None))
            )
            == 1
        )
    old_digest = hashlib.sha256(path.read_bytes()).hexdigest()
    path.unlink()  # Solo el archivo efímero de esta prueba; no afecta las cuentas locales.
    statuses, path = prepare_private_accounts(env[0], private_directory)
    assert all(item["changed"] for item in statuses)
    assert hashlib.sha256(path.read_bytes()).hexdigest() != old_digest
