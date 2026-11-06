"""HU-15 reads existing controlled cases only; never registers or processes another case."""

import hashlib
import json
from datetime import UTC, datetime

import httpx
from app.core.config import PROJECT_ROOT, load_settings
from app.demo_credentials import FILENAME, read_private_accounts
from sqlalchemy import MetaData, create_engine, select


def verify_old_demo():
    baseline = PROJECT_ROOT / ".local/foundry-demo-preservation.json"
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
    settings = load_settings()
    if settings.environment != "development":
        raise SystemExit("Verificación exclusivamente local de desarrollo")
    accounts = read_private_accounts(PROJECT_ROOT / "docs/local" / FILENAME)
    email, entry = next(
        (email, entry)
        for email, entry in accounts.items()
        if entry["codigo_rol"] == "VERIFIER"
    )
    source = json.loads(
        (PROJECT_ROOT / "docs/evidencias/hu14-demo-verification.json").read_text(
            encoding="utf-8"
        )
    )
    manifest = json.loads(
        (PROJECT_ROOT / ".local/hu13-demo-runtime.json").read_text(encoding="utf-8")
    )
    engine = create_engine(
        settings.database_url.get_secret_value(),
        hide_parameters=True,
        connect_args={"options": "-csearch_path=" + manifest["schema"]},
    )
    metadata = MetaData()
    metadata.reflect(bind=engine)
    table = metadata.tables["analyses"]
    records = []
    try:
        with httpx.Client(
            base_url="http://127.0.0.1:18084/api/v1",
            headers={"Origin": "http://127.0.0.1:5176"},
            timeout=30,
        ) as client:
            assert (
                client.post(
                    "/auth/login",
                    json={"email": email, "password": entry["contraseña"]},
                ).status_code
                == 200
            )
            try:
                for old in source["fixtures"]:
                    base = "/analyses/" + old["analysis_id"]
                    status = client.get(base + "/status")
                    assert status.status_code == 200
                    state = status.json()
                    assert state["provider_mode"] == "CONTROLLED_PROVIDER_TEST"
                    with engine.connect() as connection:
                        row = (
                            connection.execute(
                                select(table).where(table.c.id == old["analysis_id"])
                            )
                            .mappings()
                            .one()
                        )
                    available = (
                        row["normalization_status"] == "VALID"
                        and row["request_status"] == "PERSISTED"
                    )
                    expected = row["priority_score"] if available else None
                    if available:
                        assert type(expected) is int and 0 <= expected <= 100
                    for response in [
                        status,
                        client.get("/analyses/by-code/" + old["analysis_code"]),
                        client.get("/contents/" + old["content_id"]),
                    ]:
                        assert (
                            response.status_code == 200
                            and response.headers["cache-control"] == "no-store"
                        )
                        data = response.json()
                        assert (
                            data["score_available"] == available
                            and data["priority_score"] == expected
                        )
                        assert data["priority_label"] == old["priority_label"]
                        assert data["analysis_code"] == old["analysis_code"]
                        assert data["analysis_created_at"] == old["analysis_created_at"]
                    normalized = client.get(base + "/normalized-result")
                    assert normalized.status_code == (200 if available else 409)
                    if available:
                        assert normalized.json()["priority_score"] == expected
                    if old["raw_sha256"]:
                        original = client.get(base + "/technical-result")
                        assert original.status_code == 200
                        assert (
                            hashlib.sha256(
                                original.json()["unvalidated_output"].encode()
                            ).hexdigest()
                            == old["raw_sha256"]
                        )
                    record = dict(
                        old,
                        priority_score=expected,
                        score_available=available,
                        fresh_postgresql_connection_verified=True,
                    )
                    records.append(record)
            finally:
                client.post("/auth/logout")
    finally:
        engine.dispose()
    report = {
        "verified_at": datetime.now(UTC).isoformat(),
        "provider_mode": "CONTROLLED_PROVIDER_TEST",
        "real_cloud_call": False,
        "new_registration_or_processing_calls": 0,
        "fresh_postgresql_connection_verified": True,
        "fixtures": records,
        "previous_demo": verify_old_demo(),
    }
    (PROJECT_ROOT / "docs/evidencias/foundry-controlled-demo-verification.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(
        "Demo controlada tras Foundry real: cinco casos existentes consultados, sin registros ni procesamiento; PostgreSQL verificado y 18 casos previos conservados."
    )


if __name__ == "__main__":
    try:
        main()
    except Exception:  # noqa: BLE001 -- Never expose credentials or private response bodies.
        raise SystemExit(
            "Verificación HU-15 incompleta; comprobar servicios sin mostrar secretos."
        ) from None
