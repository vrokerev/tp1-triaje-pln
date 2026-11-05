"""HU-15: actual PostgreSQL/FastAPI; external inference is the documented HTTP double."""

import json
from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest
import test_inference as inference
import test_normalization as normalization
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session
from test_priority import persisted_snapshot, reads

from app.models import User

env = inference.env
provider = inference.provider


@pytest.mark.parametrize(
    "marker,score,level",
    [
        ("HU15_ZERO", 0, "HIGH"),
        ("HU15_ONE", 1, "HIGH"),
        ("HU15_75", 75, "MEDIUM"),
        ("HU15_99", 99, "LOW"),
        ("HU15_100", 100, "LOW"),
    ],
)
def test_http_score_matches_database_all_views_and_survives_readback(
    env, provider, marker, score, level
):
    inference.configure(env, provider)
    with inference.authenticated(env, "VERIFIER") as client:
        record = inference.create(client, raw=normalization.SOURCE + " " + marker)
        assert inference.run(client, record).status_code == 200
        before = persisted_snapshot(env[0], record)
        assert before[0]["priority_score"] == score and before[0]["priority_level"] == level
        assert type(before[0]["priority_score"]) is int
        for _ in range(2):
            for response in [normalization.result(client, record), *reads(client, record)]:
                assert response.status_code == 200
                data = response.json()
                assert data["score_available"] is True
                assert type(data["priority_score"]) is int and data["priority_score"] == score
                assert data["priority_level"] == level  # HIGH/0 and LOW/100 remain independent.
                assert data["analysis_code"] == record["analysis_code"]
                assert data["analysis_created_at"] == record["analysis_created_at"]
                assert (
                    "No representa una probabilidad o porcentaje de falsedad ni certeza factual"
                    in data["score_message"]
                )
                assert "revisión humana" in data["score_message"]
                assert response.headers["cache-control"] == "no-store"
        env[0].dispose()  # Following snapshot uses a fresh real connection.
        assert persisted_snapshot(env[0], record) == before
        assert len(provider.calls) == 1
        assert (
            not {"explanation", "indicators", "provider_response", "raw_text"}
            & reads(client, record)[2].json().keys()
        )


@pytest.mark.parametrize("score", [-1, 101, 1.5, 100.0, "75", True, False, None])
def test_hu13_rejects_invalid_scores_without_repair_or_numeric_presentation(env, provider, score):
    inference.configure(env, provider)
    raw = json.dumps(dict(normalization.VALID, priority_score=score))
    provider.payload = {
        "id": "controlled-hu15-invalid",
        "model": "Phi-4-mini-instruct",
        "choices": [{"finish_reason": "stop", "message": {"role": "assistant", "content": raw}}],
    }
    with inference.authenticated(env, "VERIFIER") as client:
        record = inference.create(client, raw=normalization.SOURCE)
        response = inference.run(client, record)
        assert response.status_code == 200
        assert response.json()["normalization_status"] == "INVALID"
        assert response.json()["normalization_error_code"] == "NORMALIZATION_SCORE_INVALID"
        for response in reads(client, record):
            assert response.json()["score_available"] is False
            assert response.json()["priority_score"] is None
        assert normalization.result(client, record).status_code == 409
        before = persisted_snapshot(env[0], record)
        assert before[0]["provider_response"]["content"] == raw
        assert before[0]["priority_score"] is None and not before[1]
        assert len(provider.calls) == 1


@pytest.mark.parametrize(
    "business,transport,norm,expired",
    [
        ("PENDING", None, None, False),
        ("REQUESTED", None, None, False),
        ("REQUESTED", "RUNNING", None, False),
        ("REQUESTED", "RUNNING", None, True),
        ("REQUESTED", "RESPONSE_RECEIVED", None, False),
        ("FAILED", "RESPONSE_RECEIVED", "INVALID", False),
        ("FAILED", "RESPONSE_RECEIVED", "ERROR", False),
        ("FAILED", "FAILED", None, False),
        ("REQUESTED", "RESPONSE_RECEIVED", "VALID", False),
        ("VALIDATED", "RESPONSE_RECEIVED", "VALID", False),
    ],
)
def test_no_score_for_noneligible_states_even_if_legacy_column_contains_number(
    env, business, transport, norm, expired
):
    with inference.authenticated(env, "VERIFIER") as client:
        record = inference.create(client, raw=normalization.SOURCE)
        now = datetime.now(UTC)
        # Historical-state fixtures in the isolated test schema only, never existing user cases.
        normalization.seed_response(
            env,
            record,
            request_status=business,
            inference_status=transport,
            normalization_status=norm,
            priority_level="HIGH",
            priority_score=75,
            explanation="Controlled legacy value",
            normalization_schema_version="tp1-triage-normalization-v1",
            normalization_source_sha256="a" * 64,
            normalization_checked_at=now,
            execution_deadline=now + timedelta(seconds=-10 if expired else 60),
        )
        before = persisted_snapshot(env[0], record)
        for response in reads(client, record):
            assert response.status_code == 200
            assert response.json()["score_available"] is False
            assert response.json()["priority_score"] is None
            assert "no equivale a cero" in response.json()["score_message"]
        if expired:
            assert reads(client, record)[0].json()["transport_status"] == "INTERRUPTED"
        assert normalization.result(client, record).status_code == 409
        assert persisted_snapshot(env[0], record) == before


@pytest.mark.parametrize(
    "role,expected", [(None, 401), ("ADMIN", 403), ("SUPERVISOR", 403), ("FOREIGN", 404)]
)
def test_score_queries_protect_session_roles_ownership_uuid_and_code(env, provider, role, expected):
    inference.configure(env, provider)
    with inference.authenticated(env, "VERIFIER") as owner:
        record = inference.create(owner, raw=normalization.SOURCE + " HU15_75")
        assert inference.run(owner, record).status_code == 200
    if role == "FOREIGN":
        with Session(env[0]) as session:
            session.get(User, env[2]["SUPERVISOR"]["id"]).role = "VERIFIER"
            session.commit()
        role = "SUPERVISOR"
    with inference.authenticated(env, role) if role else TestClient(env[1]) as client:
        for response in [normalization.result(client, record), *reads(client, record)]:
            assert response.status_code == expected
            assert "priority_score" not in response.text and "score_available" not in response.text
            assert response.headers["cache-control"] == "no-store"
        if expected == 404:
            assert client.get(f"/api/v1/analyses/{uuid4()}/normalized-result").status_code == 404
            assert client.get("/api/v1/analyses/not-uuid/normalized-result").status_code == 422
            assert client.get("/api/v1/analyses/by-code/not-code").status_code == 404


def test_client_cannot_write_or_replace_persisted_score(env, provider):
    inference.configure(env, provider)
    with inference.authenticated(env, "VERIFIER") as client:
        record = inference.create(client, raw=normalization.SOURCE + " HU15_75")
        assert inference.run(client, record).status_code == 200
        before = persisted_snapshot(env[0], record)
        base = "/api/v1/analyses/" + record["analysis_id"]
        assert client.post(base + "/normalize", json={"priority_score": 100}).status_code == 422
        assert client.post(base + "/run", json={"priority_score": 100}).status_code == 422
        assert (
            client.patch(base + "/normalized-result", json={"priority_score": 100}).status_code
            == 405
        )
        assert persisted_snapshot(env[0], record) == before
        assert len(provider.calls) == 1


def test_external_provider_failure_never_gets_a_default_score(env, provider):
    inference.configure(env, provider)
    provider.status = 503
    with inference.authenticated(env, "VERIFIER") as client:
        record = inference.create(client)
        assert inference.run(client, record).status_code == 502
        for response in reads(client, record):
            assert response.json()["score_available"] is False
            assert response.json()["priority_score"] is None
        assert normalization.result(client, record).status_code == 409
