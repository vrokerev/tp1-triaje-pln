"""Prepare/recover fictional HU-11 cases via API; no credential reset or direct SQL writes."""

import hashlib
import json
from datetime import UTC, datetime
from uuid import NAMESPACE_URL, uuid5

import httpx
from app.core.config import PROJECT_ROOT, load_settings
from app.demo_credentials import FILENAME, read_private_accounts

if load_settings().environment != "development":
    raise SystemExit("Demostración exclusivamente local")
accounts = read_private_accounts(PROJECT_ROOT / "docs/local" / FILENAME)
email, account = next(
    (email, account)
    for email, account in accounts.items()
    if account["codigo_rol"] == "VERIFIER"
)
raw = (PROJECT_ROOT / "docs/material-prueba/hu09/prueba-texto.pdf").read_bytes()
context = {
    "context_origin": "Fuente ficticia HU-11",
    "context_reason": "Demostración de identidad persistente. No es una noticia verificada.",
}
records = []
with httpx.Client(
    base_url="http://127.0.0.1:18080/api/v1",
    headers={"Origin": "http://127.0.0.1:5173"},
    timeout=60,
) as client:
    assert (
        client.post(
            "/auth/login", json={"email": email, "password": account["contraseña"]}
        ).status_code
        == 200
    )
    user = client.get("/auth/me").json()["id"]
    try:
        for label, endpoint in [
            ("texto-uno", "/contents/text"),
            ("texto-dos", "/contents/text"),
            ("enlace-manual", "/contents/url"),
            ("archivo-pdf", "/contents/file"),
        ]:
            key = str(
                uuid5(
                    NAMESPACE_URL,
                    "tp1-hu11-demo:"
                    + user
                    + ":"
                    + label
                    + ":"
                    + hashlib.sha256(raw).hexdigest(),
                )
            )
            data = {
                "raw_text": "TEXTO FICTICIO HU-11: "
                + label
                + ". Sin resultados de PLN.",
                "idempotency_key": key,
                **context,
            }
            if endpoint.endswith("url"):
                data.update(
                    source_url="https://ejemplo-hu11.invalid/fuente",
                    text_origin="MANUAL",
                )

            def submit(endpoint=endpoint, key=key, data=data):
                if endpoint.endswith("file"):
                    return client.post(
                        endpoint,
                        files={"file": ("prueba-texto.pdf", raw, "application/pdf")},
                        data={
                            "idempotency_key": key,
                            "context_json": json.dumps(context),
                        },
                    )
                return client.post(endpoint, json=data)

            response = submit()
            assert response.status_code in {200, 201}
            record = response.json()
            replay = submit()
            assert replay.status_code == 200
            for field in (
                "analysis_code",
                "analysis_created_at",
                "analysis_id",
                "content_id",
            ):
                assert replay.json()[field] == record[field]
            lookup = client.get("/analyses/by-code/" + record["analysis_code"])
            assert lookup.status_code == 200
            assert lookup.json()["analysis_created_at"] == record["analysis_created_at"]
            assert (
                client.get("/contents/" + record["content_id"]).json()["analysis_code"]
                == record["analysis_code"]
            )
            if endpoint.endswith("file"):
                assert (
                    client.get("/contents/" + record["content_id"] + "/file").content
                    == raw
                )
            records.append(
                {
                    "fixture": label,
                    **{
                        field: record[field]
                        for field in (
                            "content_id",
                            "analysis_id",
                            "analysis_code",
                            "analysis_created_at",
                            "analysis_status",
                        )
                    },
                    "replay_identity_stable": True,
                    "detail_url": "http://127.0.0.1:5173/contenidos/"
                    + record["content_id"],
                }
            )
        assert len({record["analysis_code"] for record in records}) == len(records)
        previous = json.loads(
            (PROJECT_ROOT / "docs/evidencias/hu10-demo-verification.json").read_text(
                encoding="utf-8"
            )
        )
        historical = []
        for case in previous["records"]:
            record = client.get("/contents/" + case["content_id"]).json()
            assert record["analysis_id"] == case["analysis_id"]
            historical.append(
                {
                    "fixture": case["fixture"],
                    "content_id": case["content_id"],
                    "analysis_code": record["analysis_code"],
                    "analysis_created_at": record["analysis_created_at"],
                }
            )
    finally:
        client.post("/auth/logout")
report = {
    "verified_at": datetime.now(UTC).isoformat(),
    "scope": "main local app, fictional cases; Azure cloud NOT verified",
    "records": records,
    "hu10_five_cases_still_available": historical,
}
(PROJECT_ROOT / "docs/evidencias/hu11-demo-verification.json").write_text(
    json.dumps(report, indent=2) + "\n", encoding="utf-8"
)
print(
    "HU-11: cuatro casos ficticios con códigos distintos, misma identidad al reintentar y cinco casos HU-10 consultables."
)
