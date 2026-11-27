"""HU-28/HU-29: auditoría administrativa y métricas operativas."""

from datetime import datetime

import pytest
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Analysis, AuditLog

pytest_plugins = ("test_admin",)

pytestmark = pytest.mark.integration


def authenticated(env, role="ADMIN"):
    from fastapi.testclient import TestClient

    client = TestClient(env[1], headers={"Origin": "http://127.0.0.1:5173"})
    record = env[2][role]
    response = client.post("/api/v1/auth/login", json={"email": record["email"], "password": record["password"]})
    assert response.status_code == 200
    return client


def test_admin_audit_endpoint_is_recent_first_and_never_exposes_secrets(env):
    client = authenticated(env, "ADMIN")
    failed = client.post("/api/v1/auth/login", json={"email": env[2]["ADMIN"]["email"], "password": "incorrect"})
    assert failed.status_code == 401

    response = client.get("/api/v1/users/audit?limit=50")
    assert response.status_code == 200
    events = response.json()
    assert any(item["action"] == "AUTH_LOGIN_SUCCEEDED" for item in events)
    assert any(item["action"] == "AUTH_LOGIN_FAILED" for item in events)
    timestamps = [datetime.fromisoformat(item["created_at"].replace("Z", "+00:00")) for item in events]
    assert timestamps == sorted(timestamps, reverse=True)
    serialized = response.text.lower()
    assert env[2]["ADMIN"]["password"].lower() not in serialized
    assert "password_hash" not in serialized
    assert "access_token" not in serialized


def test_audit_endpoint_requires_admin_and_metrics_match_database(env):
    admin_client = authenticated(env, "ADMIN")
    with Session(env[0]) as session:
        expected_users = len(session.execute(select(Analysis)).scalars().all())
        expected_audit = len(session.execute(select(AuditLog)).scalars().all())

    metrics = admin_client.get("/api/v1/users/metrics")
    assert metrics.status_code == 200
    body = metrics.json()
    assert body["analyses"]["total"] == expected_users
    assert body["users"]["total"] == 3
    assert body["users"]["active"] == 3
    assert sum(body["users"]["by_role"].values()) == 3

    for role in ("SUPERVISOR", "VERIFIER"):
        client = authenticated(env, role)
        assert client.get("/api/v1/users/audit").status_code == 403
        assert client.get("/api/v1/users/metrics").status_code == 403

    with Session(env[0]) as session:
        assert len(session.execute(select(AuditLog)).scalars().all()) >= expected_audit

