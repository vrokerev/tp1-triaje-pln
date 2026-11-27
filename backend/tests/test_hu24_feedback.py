from datetime import UTC, datetime
from uuid import uuid4

import pytest
import test_admin
from sqlalchemy.orm import Session

from app.models import User

pytestmark = pytest.mark.integration
env = test_admin.env


def case(env):
    client = test_admin.authenticated(env, "VERIFIER")
    response = client.post("/api/v1/contents/text", json={"raw_text": "Comentario de prueba.", "idempotency_key": str(uuid4())})
    assert response.status_code == 201
    return client, response.json()


def supervisor_client(env, analysis_id):
    password = "supervisor-password"
    with Session(env[0]) as session:
        supervisor = User(email="hu24-supervisor@example.invalid", role="SUPERVISOR", password_hash=test_admin.hash_password(password))
        verifier = session.get(User, env[2]["VERIFIER"]["id"])
        session.add(supervisor)
        session.flush()
        verifier.supervisor_id = supervisor.id
        session.commit()
    client = test_admin.TestClient(env[1], headers={"Origin": test_admin.ORIGIN})
    assert client.post("/api/v1/auth/login", json={"email": "hu24-supervisor@example.invalid", "password": password}).status_code == 200
    return client


def test_hu24_multiple_feedback_and_authoritative_response_relation(env):
    client, record = case(env)
    first = client.post(f"/api/v1/analyses/{record['analysis_id']}/feedback", json={"comment": "Primer comentario"})
    second = client.post(f"/api/v1/analyses/{record['analysis_id']}/feedback", json={"comment": "Segundo comentario"})
    assert first.status_code == second.status_code == 201
    supervisor = supervisor_client(env, record["analysis_id"])
    reply = supervisor.post(f"/api/v1/feedback/{first.json()['id']}/responses", json={"response": "Respuesta al primero"})
    assert reply.status_code == 201
    reloaded = client.get(f"/api/v1/analyses/{record['analysis_id']}/feedback")
    assert reloaded.status_code == 200
    items = reloaded.json()["items"]
    assert [item["comment"] for item in items] == ["Primer comentario", "Segundo comentario"]
    assert items[0]["responses"][0]["response"] == "Respuesta al primero"
    assert items[1]["responses"] == []
    assert items[0]["author_id"] == env[2]["VERIFIER"]["id"]
    assert reply.json()["created_at"] and datetime.fromisoformat(reply.json()["created_at"]) <= datetime.now(UTC)


def test_hu24_rejects_empty_comment_missing_feedback_and_unauthorized_reply(env):
    client, record = case(env)
    assert client.post(f"/api/v1/analyses/{record['analysis_id']}/feedback", json={"comment": "  "}).status_code == 422
    assert client.post(f"/api/v1/feedback/{uuid4()}/responses", json={"response": "No"}).status_code == 404
    assert client.post(f"/api/v1/analyses/{record['analysis_id']}/feedback", json={"comment": "Comentario"}).status_code == 201
    feedback_id = client.get(f"/api/v1/analyses/{record['analysis_id']}/feedback").json()["items"][0]["id"]
    assert client.post(f"/api/v1/feedback/{feedback_id}/responses", json={"response": "Sin permiso"}).status_code == 403


def test_hu24_supervisor_outside_scope_cannot_read_or_reply(env):
    client, record = case(env)
    feedback = client.post(f"/api/v1/analyses/{record['analysis_id']}/feedback", json={"comment": "Privado"}).json()
    supervisor = test_admin.authenticated(env, "SUPERVISOR")
    assert supervisor.get(f"/api/v1/analyses/{record['analysis_id']}/feedback").status_code == 404
    assert supervisor.post(f"/api/v1/feedback/{feedback['id']}/responses", json={"response": "Fuera de ámbito"}).status_code == 404
