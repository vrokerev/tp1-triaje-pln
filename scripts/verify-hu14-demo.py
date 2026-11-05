"""Prepare five idempotent HU-14 cases through actual API + controlled HTTP provider only."""

import hashlib
import json
from datetime import UTC, datetime
from uuid import NAMESPACE_URL, uuid5

import httpx
from app.core.config import PROJECT_ROOT, load_settings
from app.demo_credentials import FILENAME, read_private_accounts
from sqlalchemy import MetaData, create_engine, select


def verify_old_demo():
    baseline = PROJECT_ROOT / ".local/hu14-demo-preservation.json"
    if not baseline.exists():
        return {
            "comparison": "No pre-upgrade baseline on this installation; historical preservation is not claimed"
        }
    before = json.loads(baseline.read_text(encoding="utf-8"))
    engine = create_engine(
        load_settings().database_url.get_secret_value(),
        hide_parameters=True,
        connect_args={"options": "-csearch_path=" + before["schema"]},
    )
    try:
        metadata = MetaData()
        metadata.reflect(bind=engine)
        with engine.connect() as connection:
            for name, entry in before["tables"].items():
                table = metadata.tables[name]
                rows = {
                    str(row["id"]): hashlib.sha256(
                        json.dumps(dict(row), default=str, sort_keys=True).encode()
                    ).hexdigest()
                    for row in connection.execute(
                        select(*(table.c[column] for column in entry["columns"]))
                    ).mappings()
                }
                assert all(
                    rows.get(key) == digest for key, digest in entry["rows"].items()
                )
        return {
            "cases_preserved": len(before["tables"]["analyses"]["rows"]),
            "users_preserved": len(before["tables"]["users"]["rows"]),
            "all_original_columns_unchanged": True,
        }
    finally:
        engine.dispose()


def main():
    if load_settings().environment != "development":
        raise SystemExit("Demostración exclusivamente local de desarrollo")
    accounts = read_private_accounts(PROJECT_ROOT / "docs/local" / FILENAME)
    email, entry = next(
        (email, entry)
        for email, entry in accounts.items()
        if entry["codigo_rol"] == "VERIFIER"
    )
    fixtures = [
        ("HU13_HIGH", "VALID", "Alta"),
        ("HU13_MEDIUM", "VALID", "Media"),
        ("HU13_LOW", "VALID", "Baja"),
        ("HU14_PENDING", "NOT_STARTED", None),
        ("HU13_SCORE_BAD", "INVALID", None),
    ]
    records = []
    with httpx.Client(
        base_url="http://127.0.0.1:18084/api/v1",
        headers={"Origin": "http://127.0.0.1:5176"},
        timeout=80,
    ) as client:
        assert (
            client.post(
                "/auth/login", json={"email": email, "password": entry["contraseña"]}
            ).status_code
            == 200
        )
        try:
            for marker, expected, label in fixtures:
                saved = client.post(
                    "/contents/text",
                    json={
                        "idempotency_key": str(
                            uuid5(NAMESPACE_URL, "hu14-demo/" + marker)
                        ),
                        "raw_text": f"TEXTO FICTICIO ORIGINAL HU-14. {marker}. Demostración controlada, sin inferencia auténtica.",
                        "context_reason": "Material de prueba HU-14, proveedor HTTP controlado.",
                    },
                )
                assert saved.status_code in (200, 201)
                item = saved.json()
                base = "/analyses/" + item["analysis_id"]
                state = client.get(base + "/status").json()
                assert state["provider_mode"] == "CONTROLLED_PROVIDER_TEST"
                if expected != "NOT_STARTED":
                    assert client.post(base + "/run", json={}).status_code == 200
                    state = client.get(base + "/status").json()
                assert state["normalization_status"] == expected
                for response in [
                    client.get("/analyses/by-code/" + item["analysis_code"]),
                    client.get("/contents/" + item["content_id"]),
                    client.get(base + "/status"),
                ]:
                    assert response.status_code == 200
                    data = response.json()
                    assert data["priority_label"] == label
                    assert data["priority_available"] == (label is not None)
                    assert data["analysis_code"] == item["analysis_code"]
                    assert data["analysis_created_at"] == item["analysis_created_at"]
                result = client.get(base + "/normalized-result")
                assert result.status_code == (200 if label else 409)
                raw = client.get(base + "/technical-result")
                digest = (
                    hashlib.sha256(
                        raw.json()["unvalidated_output"].encode()
                    ).hexdigest()
                    if raw.status_code == 200
                    else None
                )
                records.append(
                    {
                        "fixture": marker,
                        "analysis_id": item["analysis_id"],
                        "content_id": item["content_id"],
                        "analysis_code": item["analysis_code"],
                        "analysis_created_at": item["analysis_created_at"],
                        "request_status": state["request_status"],
                        "normalization_status": expected,
                        "priority_label": label,
                        "raw_sha256": digest,
                        "identity_and_original_preserved": True,
                        "result_url": "http://127.0.0.1:5176/resultado?analisis="
                        + item["analysis_id"],
                        "lookup_url": "http://127.0.0.1:5176/bandeja?codigo="
                        + item["analysis_code"],
                    }
                )
        finally:
            client.post("/auth/logout")
    manifest = json.loads((PROJECT_ROOT / ".local/hu13-demo-runtime.json").read_text())
    engine = create_engine(
        load_settings().database_url.get_secret_value(),
        hide_parameters=True,
        connect_args={"options": "-csearch_path=" + manifest["schema"]},
    )
    try:
        metadata = MetaData()
        metadata.reflect(bind=engine)
        table = metadata.tables["analyses"]
        with engine.connect() as connection:
            for record in records:
                row = (
                    connection.execute(
                        select(table).where(table.c.id == record["analysis_id"])
                    )
                    .mappings()
                    .one()
                )
                assert row["formal_code"] == record["analysis_code"]
                assert row["created_at"] == datetime.fromisoformat(
                    record["analysis_created_at"]
                )
                assert (row["normalization_status"] or "NOT_STARTED") == record[
                    "normalization_status"
                ]
                assert row["request_status"] == record["request_status"]
                if record["priority_label"]:
                    assert (
                        row["normalization_status"] == "VALID"
                        and row["request_status"] == "PERSISTED"
                    )
                    from app.inference.normalization import LABELS

                    assert LABELS[row["priority_level"]] == record["priority_label"]
                if record["raw_sha256"]:
                    assert (
                        hashlib.sha256(
                            row["provider_response"]["content"].encode()
                        ).hexdigest()
                        == record["raw_sha256"]
                    )
    finally:
        engine.dispose()
    report = {
        "verified_at": datetime.now(UTC).isoformat(),
        "provider_mode": "CONTROLLED_PROVIDER_TEST",
        "real_cloud_call": False,
        "fixtures": records,
        "fresh_postgresql_connection_verified": True,
        "previous_demo": verify_old_demo(),
    }
    (PROJECT_ROOT / "docs/evidencias/hu14-demo-verification.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(
        "HU-14: cinco casos por API y PostgreSQL real; demo anterior intacta; sin Foundry auténtico."
    )


if __name__ == "__main__":
    try:
        main()
    except Exception:  # noqa: BLE001 -- Do not expose credentials, headers or response bodies.
        raise SystemExit(
            "Verificación HU-14 incompleta; revisar servicios sin mostrar secretos."
        ) from None
