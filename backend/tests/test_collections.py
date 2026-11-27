"""HU-06 collection queries against isolated real PostgreSQL and session middleware."""

from datetime import UTC, datetime

import pytest
import test_admin
import test_inference
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.models import Analysis, Content

env = test_admin.env
authenticated = test_admin.authenticated


@pytest.mark.parametrize("role,expected", [(None, 401), ("ADMIN", 403), ("SUPERVISOR", 403)])
def test_collection_requires_verifier(env, role, expected):
    with authenticated(env, role) if role else TestClient(env[1]) as client:
        assert client.get("/api/v1/analyses/records").status_code == expected


def test_empty_collection_and_out_of_range_page(env):
    with authenticated(env, "VERIFIER") as client:
        for query in ("", "?page=99"):
            result = client.get("/api/v1/analyses/records" + query)
            assert result.status_code == 200
            assert result.json()["items"] == [] and result.json()["total"] == 0


@pytest.mark.parametrize(
    "query", ["page=0", "page=-1", "page=100001", "page_size=0", "page_size=51", "page=x"]
)
def test_page_bounds(env, query):
    with authenticated(env, "VERIFIER") as client:
        assert client.get("/api/v1/analyses/records?" + query).status_code == 422


def test_real_pagination_order_and_minimal_dto(env):
    with authenticated(env, "VERIFIER") as client:
        created = [
            test_inference.create(client, raw=f"CASO FICTICIO colección {i}") for i in range(13)
        ]
        first = client.get("/api/v1/analyses/records?page_size=10")
        second = client.get("/api/v1/analyses/records?page_size=10&page=2").json()
        assert first.status_code == 200 and first.headers["cache-control"] == "no-store"
        payload = first.json()
        assert payload["total"] == second["total"] == 13
        items = payload["items"] + second["items"]
        assert [item["analysis_id"] for item in items] == [
            r["analysis_id"] for r in reversed(created)
        ]
        assert all(not item["priority_available"] and not item["score_available"] for item in items)
        assert all(item["priority_score"] is None for item in items)
        assert (
            "raw_text" not in first.text
            and "password" not in first.text
            and "provider_response" not in first.text
        )
        assert client.get("/api/v1/analyses/records?page=3").json()["total"] == 13


def test_both_ownership_columns_are_required(env):
    with authenticated(env, "VERIFIER") as client:
        one = test_inference.create(client)
        two = test_inference.create(client)
        with Session(env[0]) as session:
            session.get(Analysis, one["analysis_id"]).requested_by = env[2]["SUPERVISOR"]["id"]
            session.get(Content, two["content_id"]).created_by = env[2]["SUPERVISOR"]["id"]
            session.commit()
        assert client.get("/api/v1/analyses/records").json()["total"] == 0


def test_valid_priority_score_and_invalid_are_read_from_persisted_state(env):
    from app.inference.normalization_service import normalize

    with authenticated(env, "VERIFIER") as client:
        valid = test_inference.create(client, raw="Una evidencia literal ficticia.")
        with Session(env[0]) as session:
            case = session.get(Analysis, valid["analysis_id"])
            case.inference_status = "RESPONSE_RECEIVED"
            case.provider_response = {
                "content": '{"priority_level":"LOW","priority_score":0,"indicators":[],"explanation":"Revisión humana."}'
            }
            case.model_name = "Phi-4-mini-instruct"
            case.prompt_version = "tp1-triage-v2"
            session.commit()
        normalize(env[0], valid["analysis_id"], env[2]["VERIFIER"]["id"])
        row = client.get("/api/v1/analyses/records").json()["items"][0]
        assert row["priority_available"] and row["priority_label"] == "Baja"
        assert row["score_available"] and row["priority_score"] == 0


def test_priority_counts_are_global_and_exclude_unvalidated_records(env):
    with authenticated(env, "VERIFIER") as client:
        records = [test_inference.create(client, raw=f"Contador {level}") for level in ("HIGH", "MEDIUM", "LOW")]
        test_inference.create(client, raw="Contador pendiente")
        with Session(env[0]) as session:
            for record, level in zip(records, ("HIGH", "MEDIUM", "LOW")):
                case = session.get(Analysis, record["analysis_id"])
                case.request_status = "PERSISTED"
                case.normalization_status = "VALID"
                case.priority_level = level
                case.priority_score = 50
                case.explanation = "Controlado. Requiere revisión humana."
                case.model_name = "controlled"
                case.prompt_version = "controlled"
                case.normalization_schema_version = "controlled"
                case.normalization_source_sha256 = "0" * 64
                case.normalization_checked_at = datetime.now(UTC)
            session.commit()
        page = client.get("/api/v1/analyses/records?page_size=1").json()
        assert page["total"] == 4
        assert page["priority_counts"] == {"HIGH": 1, "MEDIUM": 1, "LOW": 1}
