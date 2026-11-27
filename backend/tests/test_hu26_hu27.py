from uuid import uuid4

import pytest
import test_admin
from sqlalchemy.orm import Session

from app.models import Analysis, User

pytestmark = pytest.mark.integration
env = test_admin.env


def test_hu26_assignment_and_hu27_panel_are_scoped_and_persistent(env):
    verifier = test_admin.authenticated(env, "VERIFIER")
    record = verifier.post("/api/v1/contents/text", json={"raw_text": "Caso operativo.", "idempotency_key": str(uuid4())}).json()
    password = "hu26-supervisor-password"
    with Session(env[0]) as session:
        supervisor = User(email="hu26-supervisor@example.invalid", role="SUPERVISOR", password_hash=test_admin.hash_password(password))
        target = User(email="hu26-target@example.invalid", role="VERIFIER", password_hash=test_admin.hash_password("target-password"))
        session.add_all([supervisor, target])
        session.flush()
        target_id = target.id
        owner = session.get(User, env[2]["VERIFIER"]["id"])
        owner.supervisor_id = supervisor.id
        target.supervisor_id = supervisor.id
        session.commit()
    client = test_admin.TestClient(env[1], headers={"Origin": test_admin.ORIGIN})
    assert client.post("/api/v1/auth/login", json={"email": "hu26-supervisor@example.invalid", "password": password}).status_code == 200
    managed = client.get("/api/v1/supervision/analyses")
    assert managed.status_code == 200 and any(item["analysis_id"] == record["analysis_id"] for item in managed.json()["items"])
    assignment = client.post(f"/api/v1/supervision/analyses/{record['analysis_id']}/assignment", json={"verifier_id": str(target_id), "expected_assignee_id": None})
    assert assignment.status_code == 201
    panel = client.get("/api/v1/supervision/panel?category=IN_REVIEW")
    assert panel.status_code == 200 and panel.json()["counts"]["IN_REVIEW"] == len(panel.json()["items"])
    with Session(env[0]) as session:
        case = session.get(Analysis, record["analysis_id"])
        assert case.assigned_to == target_id


def test_hu26_hu27_reject_verifier_and_out_of_scope_target(env):
    verifier = test_admin.authenticated(env, "VERIFIER")
    record = verifier.post("/api/v1/contents/text", json={"raw_text": "Caso privado.", "idempotency_key": str(uuid4())}).json()
    assert verifier.get("/api/v1/supervision/panel").status_code == 403
    supervisor = test_admin.authenticated(env, "SUPERVISOR")
    assert supervisor.get(f"/api/v1/supervision/analyses/{record['analysis_id']}").status_code == 404
