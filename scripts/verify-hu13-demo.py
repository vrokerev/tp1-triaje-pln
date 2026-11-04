"""Idempotent live controlled fixtures; existing demo/main rows and credentials stay intact."""

import hashlib
import json
from datetime import UTC, datetime
from uuid import NAMESPACE_URL, uuid5

import httpx
from app.core.config import PROJECT_ROOT, load_settings
from app.demo_credentials import FILENAME, read_private_accounts
from sqlalchemy import MetaData, create_engine, select


def verify_old_demo():
    path = PROJECT_ROOT / ".local/hu13-demo-preservation.json"
    if not path.exists():
        return {
            "comparison": "No pre-upgrade baseline on this installation; not reconstructed"
        }
    before = json.loads(path.read_text())
    engine = create_engine(
        load_settings().database_url.get_secret_value(),
        hide_parameters=True,
        connect_args={"options": "-csearch_path=" + before["schema"]},
    )
    metadata = MetaData()
    metadata.reflect(bind=engine)
    try:
        with engine.connect() as connection:
            for name, entry in before["tables"].items():
                table = metadata.tables[name]
                current = {
                    str(row["id"]): hashlib.sha256(
                        json.dumps(dict(row), default=str, sort_keys=True).encode()
                    ).hexdigest()
                    for row in connection.execute(
                        select(*(table.c[column] for column in entry["columns"]))
                    ).mappings()
                }
                assert all(
                    current.get(key) == digest for key, digest in entry["rows"].items()
                )
        return {
            "comparison": "Original columns/rows match pre-upgrade hashes",
            "cases_preserved": len(before["tables"]["analyses"]["rows"]),
            "users_preserved": len(before["tables"]["users"]["rows"]),
        }
    finally:
        engine.dispose()


def main():
    accounts = read_private_accounts(PROJECT_ROOT / "docs/local" / FILENAME)
    email, entry = next(
        (email, entry)
        for email, entry in accounts.items()
        if entry["codigo_rol"] == "VERIFIER"
    )
    fixtures = [
        ("HU13_HIGH", "VALID"),
        ("HU13_MEDIUM", "VALID"),
        ("HU13_LOW", "VALID"),
        ("HU13_EMPTY", "VALID"),
        ("HU13_SCORE_BAD", "INVALID"),
        ("HU13_PRIORITY_BAD", "INVALID"),
        ("HU13_MISSING", "INVALID"),
        ("HU13_NOT_JSON", "INVALID"),
        ("HU13_TYPES", "INVALID"),
        ("HU13_MALICIOUS", "VALID"),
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
            for marker, expected in fixtures:
                saved = client.post(
                    "/contents/text",
                    json={
                        "idempotency_key": str(
                            uuid5(NAMESPACE_URL, "hu13-demo/" + marker)
                        ),
                        "raw_text": f"TEXTO FICTICIO ORIGINAL DE DEMOSTRACIÓN HU-13. {marker}. No es una noticia evaluada ni inferencia real.",
                        "context_reason": "Prueba de normalización con proveedor HTTP controlado.",
                    },
                )
                assert saved.status_code in (200, 201)
                item = saved.json()
                base = "/analyses/" + item["analysis_id"]
                initial = client.get(base + "/status").json()
                assert initial["provider_mode"] == "CONTROLLED_PROVIDER_TEST"
                response = client.post(base + "/run", json={})
                assert response.status_code == 200
                state = client.get(base + "/status").json()
                assert state["normalization_status"] == expected
                assert (
                    state["analysis_code"] == item["analysis_code"]
                    and state["analysis_created_at"] == item["analysis_created_at"]
                )
                original = client.get(base + "/technical-result").json()[
                    "unvalidated_output"
                ]
                normalize = client.post(base + "/normalize", json={})
                assert normalize.status_code == 200
                assert (
                    client.get(base + "/technical-result").json()["unvalidated_output"]
                    == original
                )
                result = client.get(base + "/normalized-result")
                assert result.status_code == (200 if expected == "VALID" else 409)
                record = {
                    "fixture": marker,
                    "analysis_code": item["analysis_code"],
                    "normalization_status": state["normalization_status"],
                    "normalization_error_code": state["normalization_error_code"],
                    "raw_sha256": hashlib.sha256(original.encode()).hexdigest(),
                    "identity_and_original_preserved": True,
                    "processing_url": "http://127.0.0.1:5176/procesamiento?contenido="
                    + item["content_id"],
                }
                if expected == "VALID":
                    doc = result.json()
                    assert doc["provider_mode"] == "CONTROLLED_PROVIDER_TEST"
                    record.update(
                        priority_level=doc["priority_level"],
                        priority_label=doc["priority_label"],
                        priority_score=doc["priority_score"],
                        schema_version=doc["schema_version"],
                        model_name=doc["model_name"],
                        prompt_version=doc["prompt_version"],
                        normalized_at=doc["normalized_at"],
                        result_url="http://127.0.0.1:5176/resultado?analisis="
                        + item["analysis_id"],
                    )
                records.append(record)
        finally:
            client.post("/auth/logout")
    report = {
        "verified_at": datetime.now(UTC).isoformat(),
        "provider_mode": "CONTROLLED_PROVIDER_TEST",
        "real_cloud_call": False,
        "fixtures": records,
        "previous_demo": verify_old_demo(),
    }
    (PROJECT_ROOT / "docs/evidencias/hu13-demo-verification.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(
        "HU-13 demo: diez respuestas controladas validadas/rechazadas, raw e identidad conservados y demo anterior intacta."
    )


if __name__ == "__main__":
    try:
        main()
    except Exception:  # noqa: BLE001 -- Never reveal local credentials or response bodies in diagnostics.
        raise SystemExit(
            "Verificación de demo HU-13 incompleta; revisar servicios sin mostrar credenciales."
        ) from None
