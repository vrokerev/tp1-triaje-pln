from datetime import UTC, datetime
from uuid import uuid4

import pytest
import test_admin
from sqlalchemy.orm import Session

from app.models import Analysis, User

pytestmark = pytest.mark.integration
env = test_admin.env


def test_hu25_integrates_real_events_in_deterministic_order_and_preserves_sources(env):
    verifier = test_admin.authenticated(env, "VERIFIER")
    created = verifier.post("/api/v1/contents/text", json={"raw_text": "Texto histórico real.", "idempotency_key": str(uuid4())}).json()
    with Session(env[0]) as session:
        case = session.get(Analysis, created["analysis_id"])
        case.request_status = "PERSISTED"
        case.normalization_status = "VALID"
        case.normalization_schema_version = "test"
        case.normalization_source_sha256 = "b" * 64
        case.normalization_checked_at = datetime.now(UTC)
        case.priority_level = "MEDIUM"
        case.priority_score = 55
        case.explanation = "Explicación automática original"
        case.model_name = "model"
        case.prompt_version = "prompt"
        session.commit()
    decision = verifier.post(f"/api/v1/analyses/{created['analysis_id']}/decisions", json={"idempotency_key": str(uuid4()), "decision": "CONFIRM"})
    review = verifier.post(f"/api/v1/analyses/{created['analysis_id']}/explanation-reviews", json={"idempotency_key": str(uuid4()), "assessment": "CORRECTION", "revised_explanation": "Observación humana"})
    feedback = verifier.post(f"/api/v1/analyses/{created['analysis_id']}/feedback", json={"comment": "Comentario trazable"})
    assert decision.status_code == review.status_code == feedback.status_code == 201
    result = verifier.get(f"/api/v1/analyses/{created['analysis_id']}/history")
    assert result.status_code == 200
    items = result.json()["items"]
    assert {item["event_type"] for item in items} >= {"SYSTEM", "AUTOMATIC_RESULT", "HUMAN_DECISION", "EXPLANATION_REVIEW", "FEEDBACK"}
    assert items[-1]["details"]["comment"] == "Comentario trazable"
    assert all(item["analysis_id"] == created["analysis_id"] for item in items)
    assert all(items[index]["created_at"] <= items[index + 1]["created_at"] for index in range(len(items) - 1))
    again = verifier.get(f"/api/v1/analyses/{created['analysis_id']}/history")
    assert [item["reference_id"] for item in again.json()["items"]] == [item["reference_id"] for item in items]
    with Session(env[0]) as session:
        case = session.get(Analysis, created["analysis_id"])
        assert case.explanation == "Explicación automática original" and case.priority_score == 55


def test_hu25_denies_history_of_analysis_outside_scope(env):
    owner = test_admin.authenticated(env, "VERIFIER")
    created = owner.post("/api/v1/contents/text", json={"raw_text": "Privado.", "idempotency_key": str(uuid4())}).json()
    password = "other-hu25-password"
    with Session(env[0]) as session:
        other = User(email="hu25-other@example.invalid", role="VERIFIER", password_hash=test_admin.hash_password(password))
        session.add(other)
        session.commit()
    other_client = test_admin.TestClient(env[1], headers={"Origin": test_admin.ORIGIN})
    assert other_client.post("/api/v1/auth/login", json={"email": "hu25-other@example.invalid", "password": password}).status_code == 200
    assert other_client.get(f"/api/v1/analyses/{created['analysis_id']}/history").status_code == 404
