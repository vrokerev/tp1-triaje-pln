"""HU-14: real PostgreSQL/FastAPI; only the external provider is a controlled HTTP double."""

import hashlib
import json
from datetime import UTC, datetime
from uuid import uuid4

import pytest
import test_inference as inference
import test_normalization as normalization
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Analysis, RiskIndicator, User

env = inference.env
provider = inference.provider


def reads(client, record):
    base = "/api/v1/analyses/" + record["analysis_id"]
    return [
        client.get(base + "/status"),
        client.get("/api/v1/contents/" + record["content_id"]),
        client.get("/api/v1/analyses/by-code/" + record["analysis_code"]),
    ]


def persisted_snapshot(engine, record):
    with Session(engine) as session:
        case = session.get(Analysis, record["analysis_id"])
        fields = (
            "id",
            "formal_code",
            "created_at",
            "request_status",
            "normalization_status",
            "provider_response",
            "priority_level",
            "priority_score",
            "explanation",
            "normalization_checked_at",
            "normalization_source_sha256",
            "provider_metadata",
        )
        indicators = session.scalars(
            select(RiskIndicator)
            .where(RiskIndicator.analysis_id == case.id)
            .order_by(RiskIndicator.normalization_position)
        ).all()
        return {field: getattr(case, field) for field in fields}, [
            (item.id, item.created_at, item.indicator_type, item.severity, item.evidence_text)
            for item in indicators
        ]


@pytest.mark.parametrize(
    "marker,level,label",
    [
        ("HU13_HIGH", "HIGH", "Alta"),
        ("HU13_MEDIUM", "MEDIUM", "Media"),
        ("HU13_LOW", "LOW", "Baja"),
    ],
)
def test_http_result_lookup_detail_and_status_share_committed_priority(
    env, provider, marker, level, label
):
    inference.configure(env, provider)
    with inference.authenticated(env, "VERIFIER") as client:
        record = inference.create(client, raw=normalization.SOURCE + " " + marker)
        assert inference.run(client, record).status_code == 200
        before = persisted_snapshot(env[0], record)
        assert before[0]["priority_level"] == level
        for _ in range(2):
            result = normalization.result(client, record)
            assert result.status_code == 200
            for response in [result, *reads(client, record)]:
                assert response.status_code == 200
                data = response.json()
                assert (
                    data["priority_available"],
                    data["priority_level"],
                    data["priority_label"],
                ) == (True, level, label)
                assert data["analysis_code"] == record["analysis_code"]
                assert data["analysis_created_at"] == record["analysis_created_at"]
                assert "revisión humana" in data["priority_message"]
                assert "No representa una verificación de veracidad" in data["priority_message"]
                assert data["priority_provider_mode"] == "CONTROLLED_PROVIDER_TEST"
                assert response.headers["cache-control"] == "no-store"
            assert result.json()["priority_score"] == before[0]["priority_score"]
            assert len(result.json()["indicators"]) == len(before[1])
        assert persisted_snapshot(env[0], record) == before
        assert len(provider.calls) == 1
        lookup = reads(client, record)[2].json()
        assert (
            not {"priority_score", "explanation", "indicators", "provider_response", "raw_text"}
            & lookup.keys()
        )


@pytest.mark.parametrize(
    "level,score,label", [("LOW", 100, "Baja"), ("MEDIUM", 0, "Media"), ("HIGH", 1, "Alta")]
)
def test_priority_is_stored_level_and_not_a_score_threshold(env, level, score, label):
    with inference.authenticated(env, "VERIFIER") as client:
        record = inference.create(client, raw=normalization.SOURCE)
        normalization.seed_response(
            env, record, dict(normalization.VALID, priority_level=level, priority_score=score)
        )
        assert normalization.normalize(client, record).status_code == 200
        assert normalization.result(client, record).json()["priority_label"] == label
        assert all(response.json()["priority_label"] == label for response in reads(client, record))


@pytest.mark.parametrize(
    "business,transport,norm",
    [
        ("PENDING", None, None),
        ("REQUESTED", None, None),
        ("REQUESTED", "RUNNING", None),
        ("REQUESTED", "RESPONSE_RECEIVED", None),
        ("FAILED", "RESPONSE_RECEIVED", "INVALID"),
        ("FAILED", "RESPONSE_RECEIVED", "ERROR"),
        ("FAILED", "FAILED", None),
        ("REQUESTED", "RESPONSE_RECEIVED", "VALID"),
        ("VALIDATED", "RESPONSE_RECEIVED", "VALID"),
    ],
)
def test_noneligible_states_never_expose_a_definitive_priority(env, business, transport, norm):
    with inference.authenticated(env, "VERIFIER") as client:
        record = inference.create(client, raw=normalization.SOURCE)
        raw = json.dumps(normalization.VALID)
        now = datetime.now(UTC)
        # Historical/inconsistent states are SQL fixtures in this test's isolated schema only.
        normalization.seed_response(
            env,
            record,
            request_status=business,
            inference_status=transport,
            normalization_status=norm,
            priority_level="HIGH",
            priority_score=83,
            explanation="HIGH is not evidence of validity",
            normalization_schema_version="tp1-triage-normalization-v1",
            normalization_source_sha256=hashlib.sha256(raw.encode()).hexdigest(),
            normalization_checked_at=now,
            execution_deadline=now,
        )
        before = persisted_snapshot(env[0], record)
        for response in reads(client, record):
            assert response.status_code == 200
            data = response.json()
            assert data["priority_available"] is False
            assert data["priority_level"] is data["priority_label"] is None
            assert "no disponible" in data["priority_message"]
        assert normalization.result(client, record).status_code == 409
        assert persisted_snapshot(env[0], record) == before


@pytest.mark.parametrize("marker", ["HU13_SCORE_BAD", "HU13_PRIORITY_BAD"])
def test_real_invalid_http_response_has_no_priority_even_with_raw_high(env, provider, marker):
    inference.configure(env, provider)
    with inference.authenticated(env, "VERIFIER") as client:
        record = inference.create(client, raw=normalization.SOURCE + " " + marker)
        assert inference.run(client, record).status_code == 200
        assert normalization.result(client, record).status_code == 409
        assert all(response.json()["priority_label"] is None for response in reads(client, record))
        assert len(provider.calls) == 1


def test_real_provider_failure_has_no_priority(env, provider):
    inference.configure(env, provider)
    provider.status = 503
    with inference.authenticated(env, "VERIFIER") as client:
        record = inference.create(client)
        assert inference.run(client, record).status_code == 502
        assert all(
            response.json()["priority_available"] is False for response in reads(client, record)
        )
        assert normalization.result(client, record).status_code == 409
        assert len(provider.calls) == 1


@pytest.mark.parametrize(
    "role,expected", [(None, 401), ("ADMIN", 403), ("SUPERVISOR", 403), ("FOREIGN", 404)]
)
def test_all_priority_queries_require_session_role_and_both_owners(env, provider, role, expected):
    inference.configure(env, provider)
    with inference.authenticated(env, "VERIFIER") as owner:
        record = inference.create(owner, raw=normalization.SOURCE + " HU13_HIGH")
        assert inference.run(owner, record).status_code == 200
    if role == "FOREIGN":
        with Session(env[0]) as session:
            session.get(User, env[2]["SUPERVISOR"]["id"]).role = "VERIFIER"
            session.commit()
        role = "SUPERVISOR"
    with inference.authenticated(env, role) if role else TestClient(env[1]) as client:
        for response in [normalization.result(client, record), *reads(client, record)]:
            assert response.status_code == expected
            assert "priority_label" not in response.text and "Alta" not in response.text
            assert response.headers["cache-control"] == "no-store"
        if expected == 404:
            assert client.get("/api/v1/analyses/by-code/AN-999999999999").status_code == 404
            assert client.get("/api/v1/analyses/by-code/not-a-code").status_code == 404
            assert client.get(f"/api/v1/analyses/{uuid4()}/normalized-result").status_code == 404
            assert client.get("/api/v1/analyses/not-a-uuid/normalized-result").status_code == 422
