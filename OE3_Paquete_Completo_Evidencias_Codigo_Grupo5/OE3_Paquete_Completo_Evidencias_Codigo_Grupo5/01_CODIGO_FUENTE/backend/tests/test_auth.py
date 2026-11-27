import secrets
from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import func, select, update
from sqlalchemy.orm import Session

from app.auth.models import AuthSession
from app.auth.router import COOKIE, LoginLimiter
from app.auth.security import hash_password, token_digest, verify_password
from app.core.config import Settings, load_settings
from app.demo_accounts import DEMO_ACCOUNTS, prepare_accounts
from app.main import create_app
from app.models import User

ORIGIN = "http://127.0.0.1:5173"
pytestmark = pytest.mark.integration


@pytest.fixture
def client(pg_engine):
    app = create_app(load_settings())
    app.state.engine = pg_engine
    with TestClient(app, headers={"Origin": ORIGIN}) as client:
        yield client


@pytest.fixture
def account(pg_engine):
    def create(role="VERIFIER", active=True):
        password = secrets.token_urlsafe(24)
        email = f"auth-{uuid4().hex}@example.invalid"
        with Session(pg_engine) as session:
            row = User(
                email=email,
                password_hash=hash_password(password),
                role=role,
                is_active=active,
                is_demo=True,
            )
            session.add(row)
            session.flush()
            user_id = row.id
            session.commit()
        return email, password, user_id

    return create


def login(client, account):
    email, password, _ = account
    return client.post("/api/v1/auth/login", json={"email": email, "password": password})


@pytest.mark.parametrize("role", ["VERIFIER", "SUPERVISOR", "ADMIN"])
def test_valid_login_and_backend_role_permissions(client, account, role):
    credentials = account(role)
    response = login(client, credentials)
    assert response.status_code == 200
    assert response.json()["role"] == role
    assert response.json()["is_demo"] is True
    assert "password" not in response.text and "token" not in response.text
    cookie = response.headers["set-cookie"]
    assert "HttpOnly" in cookie and "SameSite=strict" in cookie and "Path=/api/v1" in cookie
    assert response.headers["cache-control"] == "no-store"
    assert client.get("/api/v1/auth/me").json()["email"] == credentials[0]
    assert client.get(f"/api/v1/access/{role}").status_code == 200
    for other in {"VERIFIER", "SUPERVISOR", "ADMIN"} - {role}:
        assert client.get(f"/api/v1/access/{other}").status_code == 403


def test_wrong_password_missing_email_and_inactive_same_generic_error(client, account):
    email, password, _ = account()
    inactive = account(active=False)
    requests = [
        {"email": email, "password": secrets.token_urlsafe(24)},
        {"email": f"missing-{uuid4().hex}@example.invalid", "password": password},
        {"email": inactive[0], "password": inactive[1]},
    ]
    results = [client.post("/api/v1/auth/login", json=data) for data in requests]
    assert all(r.status_code == 401 for r in results)
    assert all(r.json() == {"detail": "Correo o contraseña incorrectos"} for r in results)
    assert all("set-cookie" not in r.headers for r in results)


@pytest.mark.parametrize(
    "payload",
    [
        {},
        {"email": "", "password": ""},
        {"email": "bad", "password": ""},
        {"email": "a@example.invalid"},
    ],
)
def test_required_fields_and_safe_validation(client, payload):
    response = client.post("/api/v1/auth/login", json=payload)
    assert response.status_code == 422
    assert set(response.json()) == {"detail"}
    assert "input" not in response.text


@pytest.mark.parametrize(
    "path", ["/auth/me", "/access/VERIFIER", "/access/SUPERVISOR", "/access/ADMIN"]
)
def test_protected_endpoints_reject_anonymous(client, path):
    assert client.get("/api/v1" + path).status_code == 401


def test_logout_revokes_server_session_and_replay(client, account):
    assert login(client, account()).status_code == 200
    token = client.cookies.get(COOKIE)
    assert client.post("/api/v1/auth/logout").status_code == 204
    assert client.get("/api/v1/auth/me").status_code == 401
    client.cookies.set(COOKIE, token, path="/api/v1")
    assert client.get("/api/v1/auth/me").status_code == 401
    assert client.post("/api/v1/auth/logout").status_code == 204


def test_expiry_and_disabled_account_are_checked_in_database(client, account, pg_engine):
    credentials = account()
    assert login(client, credentials).status_code == 200
    token = client.cookies.get(COOKIE)
    with Session(pg_engine) as session:
        session.execute(
            update(AuthSession)
            .where(AuthSession.token_hash == token_digest(token))
            .values(
                created_at=datetime.now(UTC) - timedelta(hours=2),
                expires_at=datetime.now(UTC) - timedelta(hours=1),
            )
        )
        session.commit()
    assert client.get("/api/v1/auth/me").status_code == 401
    assert login(client, credentials).status_code == 200
    with Session(pg_engine) as session:
        session.execute(update(User).where(User.id == credentials[2]).values(is_active=False))
        session.commit()
    assert client.get("/api/v1/auth/me").status_code == 401


def test_role_is_reloaded_not_trusted_from_browser(client, account, pg_engine):
    credentials = account()
    assert login(client, credentials).status_code == 200
    # Mutación exclusivamente de fixture aislada para comprobar lectura de permisos vigentes.
    with Session(pg_engine) as session:
        session.execute(update(User).where(User.id == credentials[2]).values(role="ADMIN"))
        session.commit()
    assert client.get("/api/v1/access/VERIFIER").status_code == 403
    assert client.get("/api/v1/access/ADMIN").status_code == 200


def test_password_hash_and_session_digest_survive_new_connection(client, account, pg_engine):
    email, password, user_id = account()
    assert login(client, (email.upper(), password, user_id)).status_code == 200
    token = client.cookies.get(COOKIE)
    pg_engine.dispose()
    with Session(pg_engine) as session:
        user = session.get(User, user_id)
        assert user.password_hash.startswith("$argon2id$")
        assert user.password_hash != password and verify_password(user.password_hash, password)
        stored = session.scalar(select(AuthSession).where(AuthSession.user_id == user_id))
        assert stored.token_hash == token_digest(token) and stored.token_hash != token


def test_cross_origin_and_missing_origin_posts_rejected(client, account):
    credentials = account()
    for origin in ["https://untrusted.invalid", "null", ""]:
        response = client.post(
            "/api/v1/auth/login",
            headers={"Origin": origin},
            json={"email": credentials[0], "password": credentials[1]},
        )
        assert response.status_code == 403
    assert login(client, credentials).status_code == 200
    assert (
        client.post(
            "/api/v1/auth/logout", headers={"Origin": "https://untrusted.invalid"}
        ).status_code
        == 403
    )
    assert client.get("/api/v1/auth/me").status_code == 200


def test_session_rotation_prevents_reusing_old_cookie(client, account):
    credentials = account()
    assert login(client, credentials).status_code == 200
    first = client.cookies.get(COOKIE)
    assert login(client, credentials).status_code == 200
    second = client.cookies.get(COOKIE)
    assert first != second
    client.cookies.clear()
    client.cookies.set(COOKIE, first, path="/api/v1")
    assert client.get("/api/v1/auth/me").status_code == 401


def test_rate_limiter_is_bounded_and_rejects_repeated_attempts():
    from fastapi import HTTPException

    limiter = LoginLimiter()
    for _ in range(30):
        limiter.check("integration-test")
    with pytest.raises(HTTPException) as error:
        limiter.check("integration-test")
    assert error.value.status_code == 429


def test_production_requires_secure_cookie():
    from pydantic import ValidationError

    with pytest.raises(ValidationError):
        Settings(
            database_url=load_settings().database_url,
            environment="production",
            session_cookie_secure=False,
        )


def test_demo_seed_idempotent_and_reset_only_explicit(pg_engine):
    passwords = {email: secrets.token_urlsafe(24) for email in DEMO_ACCOUNTS.values()}
    statuses = prepare_accounts(pg_engine, passwords.__getitem__)
    assert all(status == "creada" for _, status in statuses)
    assert all(
        status == "conservada"
        for _, status in prepare_accounts(
            pg_engine, lambda _: pytest.fail("No debe pedir ni cambiar claves existentes")
        )
    )
    with Session(pg_engine) as session:
        before = {
            u.email: u.password_hash
            for u in session.scalars(select(User).where(User.email.in_(DEMO_ACCOUNTS.values())))
        }
        assert len(before) == 3
    new_passwords = {email: secrets.token_urlsafe(24) for email in DEMO_ACCOUNTS.values()}
    prepare_accounts(pg_engine, new_passwords.__getitem__, reset=True)
    with Session(pg_engine) as session:
        for user in session.scalars(select(User).where(User.email.in_(DEMO_ACCOUNTS.values()))):
            assert user.password_hash != before[user.email]
            assert verify_password(user.password_hash, new_passwords[user.email])
        assert (
            session.scalar(
                select(func.count(User.id)).where(User.email.in_(DEMO_ACCOUNTS.values()))
            )
            == 3
        )


def test_demo_preparation_refuses_existing_non_demo_without_changes(
    pg_engine, account, monkeypatch
):
    import app.demo_accounts as demo

    email, _, user_id = account()
    with Session(pg_engine) as session:
        row = session.get(User, user_id)
        row.is_demo = False
        original_hash = row.password_hash
        session.commit()
    monkeypatch.setattr(demo, "DEMO_ACCOUNTS", {"VERIFIER": email})
    with pytest.raises(ValueError, match="ningún cambio"):
        demo.prepare_accounts(pg_engine, lambda _: secrets.token_urlsafe(24), reset=True)
    with Session(pg_engine) as session:
        row = session.get(User, user_id)
        assert row.password_hash == original_hash and row.is_demo is False


def test_explicit_demo_reset_revokes_existing_sessions(client, pg_engine, account, monkeypatch):
    import app.demo_accounts as demo

    credentials = account()
    assert login(client, credentials).status_code == 200
    monkeypatch.setattr(demo, "DEMO_ACCOUNTS", {"VERIFIER": credentials[0]})
    new_password = secrets.token_urlsafe(24)
    demo.prepare_accounts(pg_engine, lambda _: new_password, reset=True)
    assert client.get("/api/v1/auth/me").status_code == 401
    assert login(client, credentials).status_code == 401
    assert login(client, (credentials[0], new_password, credentials[2])).status_code == 200
