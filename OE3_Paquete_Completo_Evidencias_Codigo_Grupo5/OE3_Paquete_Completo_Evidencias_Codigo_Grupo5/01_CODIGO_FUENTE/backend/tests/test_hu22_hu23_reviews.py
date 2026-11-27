"""HU-22/HU-23: decisiones humanas y evaluación independiente de explicación."""

from datetime import UTC, datetime
from uuid import uuid4

import pytest
import test_admin
from sqlalchemy.orm import Session

from app.auth.security import hash_password
from app.models import Analysis, User

pytestmark = pytest.mark.integration
env = test_admin.env
authenticated = test_admin.authenticated


def create_persisted_case(env):
    client = authenticated(env, "VERIFIER")
    response = client.post(
        "/api/v1/contents/text",
        json={"raw_text": "Texto original de prueba para revisión humana.", "idempotency_key": str(uuid4())},
    )
    assert response.status_code == 201
    record = response.json()
    with Session(env[0]) as session:
        case = session.get(Analysis, record["analysis_id"])
        case.request_status = "PERSISTED"
        case.normalization_status = "VALID"
        case.normalization_schema_version = "test-schema"
        case.normalization_source_sha256 = "a" * 64
        case.normalization_checked_at = datetime.now(UTC)
        case.priority_level = "HIGH"
        case.priority_score = 88
        case.explanation = "Explicación automática original."
        case.model_name = "test-model"
        case.prompt_version = "test-prompt"
        session.commit()
    return client, record, ("HIGH", 88, "Explicación automática original.")


@pytest.mark.parametrize("decision", ["CONFIRM", "ADJUST", "DISCARD"])
def test_hu22_decisions_persist_and_replay_without_mutating_automatic_result(env, decision):
    client, record, original = create_persisted_case(env)
    payload = {"idempotency_key": str(uuid4()), "decision": decision}
    if decision == "ADJUST":
        payload.update(corrected_priority="LOW", justification="La evidencia requiere menor prioridad.")
    first = client.post(f"/api/v1/analyses/{record['analysis_id']}/decisions", json=payload)
    assert first.status_code == 201 and first.json()["replayed"] is False
    replay = client.post(f"/api/v1/analyses/{record['analysis_id']}/decisions", json=payload)
    assert replay.status_code == 201 and replay.json()["replayed"] is True
    history = client.get(f"/api/v1/analyses/{record['analysis_id']}/decisions")
    assert history.status_code == 200 and len(history.json()["items"]) == 1
    item = history.json()["items"][0]
    assert item["decision"] == decision and item["author_id"] == env[2]["VERIFIER"]["id"]
    assert item["created_at"] and datetime.fromisoformat(item["created_at"]) <= datetime.now(UTC)
    if decision == "ADJUST":
        assert item["corrected_priority"] == "LOW" and item["justification"]
    with Session(env[0]) as session:
        case = session.get(Analysis, record["analysis_id"])
        assert (case.priority_level, case.priority_score, case.explanation) == original


@pytest.mark.parametrize(
    "payload",
    [
        {"decision": "ADJUST", "corrected_priority": None, "justification": "Falta prioridad."},
        {"decision": "ADJUST", "corrected_priority": "LOW", "justification": "   "},
    ],
)
def test_hu22_adjust_requires_priority_and_justification(env, payload):
    client, record, _ = create_persisted_case(env)
    response = client.post(
        f"/api/v1/analyses/{record['analysis_id']}/decisions",
        json={"idempotency_key": str(uuid4()), **payload},
    )
    assert response.status_code == 422


@pytest.mark.parametrize("assessment,revision", [("ADEQUATE", None), ("CORRECTION", "Explicación revisada por el verificador.")])
def test_hu23_reviews_persist_history_and_preserve_original(env, assessment, revision):
    client, record, original = create_persisted_case(env)
    payload = {"idempotency_key": str(uuid4()), "assessment": assessment, "revised_explanation": revision}
    response = client.post(f"/api/v1/analyses/{record['analysis_id']}/explanation-reviews", json=payload)
    assert response.status_code == 201
    history = client.get(f"/api/v1/analyses/{record['analysis_id']}/explanation-reviews")
    assert history.status_code == 200 and len(history.json()["items"]) == 1
    item = history.json()["items"][0]
    assert item["assessment"] == assessment and item["author_id"] == env[2]["VERIFIER"]["id"]
    assert item["created_at"]
    assert item["revised_explanation"] == revision
    with Session(env[0]) as session:
        case = session.get(Analysis, record["analysis_id"])
        assert (case.priority_level, case.priority_score, case.explanation) == original


def test_hu23_rejects_empty_correction(env):
    client, record, _ = create_persisted_case(env)
    response = client.post(
        f"/api/v1/analyses/{record['analysis_id']}/explanation-reviews",
        json={"idempotency_key": str(uuid4()), "assessment": "CORRECTION", "revised_explanation": "  "},
    )
    assert response.status_code == 422


def test_hu22_hu23_deny_non_owner_and_non_verifier(env):
    client, record, _ = create_persisted_case(env)
    password = "other-verifier-password"
    with Session(env[0]) as session:
        other = User(email="other-verifier@example.invalid", role="VERIFIER", password_hash=hash_password(password))
        session.add(other)
        session.commit()
    other_client = test_admin.TestClient(env[1], headers={"Origin": test_admin.ORIGIN})
    login = other_client.post("/api/v1/auth/login", json={"email": "other-verifier@example.invalid", "password": password})
    assert login.status_code == 200
    path = f"/api/v1/analyses/{record['analysis_id']}"
    assert other_client.get(path + "/decisions").status_code == 404
    assert other_client.get(path + "/explanation-reviews").status_code == 404
    assert other_client.post(path + "/decisions", json={"idempotency_key": str(uuid4()), "decision": "CONFIRM"}).status_code == 404
    assert other_client.post(path + "/explanation-reviews", json={"idempotency_key": str(uuid4()), "assessment": "ADEQUATE"}).status_code == 404
