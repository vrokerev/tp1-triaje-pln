"""HU-05: PostgreSQL real y esquemas aislados, nunca noticias ni casos de aplicación."""

import secrets
from concurrent.futures import ThreadPoolExecutor
from uuid import uuid4

import pytest
import test_admin
from fastapi.testclient import TestClient
from sqlalchemy import select, text
from sqlalchemy.orm import Session
from test_admin import ORIGIN, authenticated

from app.auth.security import hash_password
from app.demo_credentials import prepare_private_accounts, read_private_accounts
from app.demo_supervisor import SECOND_EMAIL, original_signature, prepare_second_supervisor
from app.models import Analysis, AnalysisAssignment, AuditLog, Content, RiskIndicator, User

pytestmark = pytest.mark.integration


env = test_admin.env
private_demo_directory = test_admin.private_directory


def assign(client, env, supervisor=None, expected=None, target=None):
    return client.patch(
        f"/api/v1/users/{target or env[2]['VERIFIER']['id']}/supervisor",
        json={
            "supervisor_id": supervisor or env[2]["SUPERVISOR"]["id"],
            "expected_supervisor_id": expected,
        },
    )


def second_supervisor(env, active=True):
    with Session(env[0]) as session:
        user = User(
            email="second@example.invalid",
            role="SUPERVISOR",
            is_demo=True,
            is_active=active,
            password_hash=hash_password(secrets.token_urlsafe(24)),
        )
        session.add(user)
        session.flush()
        user_id = str(user.id)
        session.commit()
    return user_id


def test_assignment_query_and_new_connection_persistence(env):
    with authenticated(env) as client:
        before = client.get("/api/v1/users/supervision").json()
        assert before["verifiers"][0]["supervisor_id"] is None
        assert {u["role"] for u in before["supervisors"]} == {"SUPERVISOR"}
        assert "password" not in str(before)
        result = assign(client, env)
        assert result.status_code == 200 and result.json()["changed"]
        row = client.get("/api/v1/users/supervision").json()["verifiers"][0]
        assert row["supervisor_id"] == env[2]["SUPERVISOR"]["id"]
        assert row["supervisor_email"] == env[2]["SUPERVISOR"]["email"]
        # HU-04 sigue operativo e impide cambios incompatibles, sin borrar el vínculo.
        for role_target in ("SUPERVISOR", "VERIFIER"):
            response = client.patch(
                f"/api/v1/users/{env[2][role_target]['id']}/role", json={"role": "ADMIN"}
            )
            assert response.status_code == 409
    with Session(env[0]) as session:
        assert (
            str(session.get(User, env[2]["VERIFIER"]["id"]).supervisor_id)
            == env[2]["SUPERVISOR"]["id"]
        )


def test_reassignment_preserves_all_previous_analysis_and_related_data(env):
    other = second_supervisor(env)
    with Session(env[0]) as session:
        verifier_id = env[2]["VERIFIER"]["id"]
        content = Content(
            created_by=verifier_id,
            content_type="TEXT",
            raw_text="Fixture aislada HU-05: conservación de análisis, no noticia real.",
        )
        session.add(content)
        session.flush()
        analysis = Analysis(
            code="HU05-TEST-" + uuid4().hex,
            idempotency_key=uuid4(),
            content_id=content.id,
            requested_by=verifier_id,
            assigned_to=verifier_id,
        )
        session.add(analysis)
        session.flush()
        session.add_all(
            [
                RiskIndicator(
                    analysis_id=analysis.id,
                    indicator_type="INTEGRITY_TEST",
                    severity="LOW",
                    evidence_text="Fixture técnica",
                ),
                AnalysisAssignment(
                    analysis_id=analysis.id,
                    assigned_by=env[2]["ADMIN"]["id"],
                    assigned_to=verifier_id,
                ),
            ]
        )
        session.commit()
    tables = (
        Analysis.__table__,
        Content.__table__,
        RiskIndicator.__table__,
        AnalysisAssignment.__table__,
    )

    def snapshot():
        with env[0].connect() as connection:
            return {
                table.name: [
                    dict(row)
                    for row in connection.execute(select(table).order_by(table.c.id)).mappings()
                ]
                for table in tables
            }

    before = snapshot()
    with authenticated(env) as client:
        assert assign(client, env).status_code == 200
        assert (
            assign(client, env, supervisor=other, expected=env[2]["SUPERVISOR"]["id"]).status_code
            == 200
        )
        assert (
            client.get("/api/v1/users/supervision").json()["verifiers"][0]["supervisor_id"] == other
        )
        # El supervisor anterior sin asociados sí puede cambiar de rol.
        assert (
            client.patch(
                f"/api/v1/users/{env[2]['SUPERVISOR']['id']}/role", json={"role": "ADMIN"}
            ).status_code
            == 200
        )
    assert snapshot() == before


@pytest.mark.parametrize("role", ["ADMIN", "VERIFIER"])
def test_wrong_supervisor_role_and_self_assignment_rejected(env, role):
    with authenticated(env) as client:
        assert assign(client, env, supervisor=env[2][role]["id"]).status_code == 422
    with Session(env[0]) as session:
        assert session.get(User, env[2]["VERIFIER"]["id"]).supervisor_id is None


@pytest.mark.parametrize("role", ["ADMIN", "SUPERVISOR"])
def test_target_must_be_verifier(env, role):
    with authenticated(env) as client:
        assert assign(client, env, target=env[2][role]["id"]).status_code == 422


@pytest.mark.parametrize("missing", ["verifier", "supervisor"])
def test_missing_user_rejected(env, missing):
    with authenticated(env) as client:
        result = assign(
            client,
            env,
            **({"target": str(uuid4())} if missing == "verifier" else {"supervisor": str(uuid4())}),
        )
        assert result.status_code == 404


@pytest.mark.parametrize("role,expected", [(None, 401), ("VERIFIER", 403), ("SUPERVISOR", 403)])
def test_only_admin_can_read_and_modify_hierarchy(env, role, expected):
    with (
        authenticated(env, role) if role else TestClient(env[1], headers={"Origin": ORIGIN})
    ) as client:
        assert client.get("/api/v1/users/supervision").status_code == expected
        assert assign(client, env).status_code == expected
    with Session(env[0]) as session:
        assert session.get(User, env[2]["VERIFIER"]["id"]).supervisor_id is None


@pytest.mark.parametrize(
    "payload",
    [
        {},
        {"supervisor_id": "bad", "expected_supervisor_id": None},
        {"supervisor_id": None, "expected_supervisor_id": None},
    ],
)
def test_required_fields_uuid_and_non_null_supervisor(env, payload):
    with authenticated(env) as client:
        response = client.patch(
            f"/api/v1/users/{env[2]['VERIFIER']['id']}/supervisor", json=payload
        )
        assert response.status_code == 422


def test_same_relationship_is_idempotent_and_stale_reassignment_conflicts(env):
    other = second_supervisor(env)
    with authenticated(env) as client:
        assert assign(client, env).json()["changed"]
        assert assign(client, env).json()["changed"] is False
        assert assign(client, env, supervisor=other).status_code == 409
        assert (
            assign(client, env, supervisor=other, expected=env[2]["SUPERVISOR"]["id"]).status_code
            == 200
        )
    with Session(env[0]) as session:
        events = list(
            session.scalars(select(AuditLog).where(AuditLog.action == "USER_SUPERVISOR_CHANGED"))
        )
        assert len(events) == 2 and all(
            str(event.user_id) == env[2]["ADMIN"]["id"] for event in events
        )
        assert all(event.created_at.tzinfo for event in events)


def test_inactive_supervisor_with_valid_role_is_not_arbitrarily_excluded(env):
    other = second_supervisor(env, active=False)
    with authenticated(env) as client:
        assert other in {
            u["id"] for u in client.get("/api/v1/users/supervision").json()["supervisors"]
        }
        assert assign(client, env, supervisor=other).status_code == 200


def test_concurrent_assignments_accept_one_and_reject_stale_one(env):
    other = second_supervisor(env)

    def write(supervisor):
        with authenticated(env) as client:
            return assign(client, env, supervisor=supervisor).status_code

    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(write, [other, env[2]["SUPERVISOR"]["id"]]))
    assert sorted(results) == [200, 409]


def test_role_change_racing_assignment_keeps_relationship_valid(env):
    def operation(kind):
        with authenticated(env) as client:
            if kind == "assign":
                return assign(client, env).status_code
            return client.patch(
                f"/api/v1/users/{env[2]['SUPERVISOR']['id']}/role", json={"role": "VERIFIER"}
            ).status_code

    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(operation, ["assign", "role"]))
    assert results in ([200, 409], [422, 200])
    with Session(env[0]) as session:
        verifier = session.get(User, env[2]["VERIFIER"]["id"])
        supervisor = session.get(User, env[2]["SUPERVISOR"]["id"])
        assert verifier.supervisor_id is None or supervisor.role == "SUPERVISOR"


def test_atomic_rollback_if_audit_fails_and_origin_guard(env):
    with env[0].begin() as connection:
        connection.execute(
            text(
                "ALTER TABLE audit_logs ADD CONSTRAINT hu05_fail CHECK (action <> 'USER_SUPERVISOR_CHANGED')"
            )
        )
    with authenticated(env) as client:
        assert assign(client, env).status_code == 503
        assert (
            client.patch(
                f"/api/v1/users/{env[2]['VERIFIER']['id']}/supervisor",
                json={"supervisor_id": env[2]["SUPERVISOR"]["id"], "expected_supervisor_id": None},
                headers={"Origin": "https://untrusted.invalid"},
            ).status_code
            == 403
        )
    with Session(env[0]) as session:
        assert session.get(User, env[2]["VERIFIER"]["id"]).supervisor_id is None


def test_second_demo_idempotent_preserves_original_credentials_and_legacy_preparer(
    env, private_demo_directory
):
    _, path = prepare_private_accounts(env[0], private_demo_directory)
    signature = original_signature(env[0], read_private_accounts(path))
    changed, before = prepare_second_supervisor(env[0], private_demo_directory)
    assert changed and before == signature
    assert prepare_second_supervisor(env[0], private_demo_directory)[0] is False
    # El preparador previo tampoco debe perder las nuevas credenciales.
    prepare_private_accounts(env[0], private_demo_directory)
    accounts = read_private_accounts(path)
    assert len(accounts) == 4 and original_signature(env[0], accounts) == signature
    with TestClient(env[1], headers={"Origin": ORIGIN}) as client:
        response = client.post(
            "/api/v1/auth/login",
            json={"email": SECOND_EMAIL, "password": accounts[SECOND_EMAIL]["contraseña"]},
        )
        assert response.status_code == 200 and response.json()["role"] == "SUPERVISOR"


def test_second_demo_never_overwrites_non_demo_conflict(env, private_demo_directory):
    _, path = prepare_private_accounts(env[0], private_demo_directory)
    signature = original_signature(env[0], read_private_accounts(path))
    with Session(env[0]) as session:
        session.add(
            User(
                email=SECOND_EMAIL,
                role="SUPERVISOR",
                is_demo=False,
                password_hash=hash_password(secrets.token_urlsafe(24)),
            )
        )
        session.commit()
    with pytest.raises(ValueError, match="Conflicto"):
        prepare_second_supervisor(env[0], private_demo_directory)
    assert original_signature(env[0], read_private_accounts(path)) == signature
    assert SECOND_EMAIL not in read_private_accounts(path)
