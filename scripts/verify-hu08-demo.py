"""Read existing private credentials in memory; operate only on the isolated demo server."""

import json
from datetime import UTC, datetime
from uuid import uuid4

import httpx
from app.core.config import PROJECT_ROOT
from app.demo_credentials import FILENAME, read_private_accounts

base = "http://127.0.0.1:18082/api/v1"
origin = "http://127.0.0.1:5175"
accounts = read_private_accounts(PROJECT_ROOT / "docs/local" / FILENAME)
roles = []
records = []
for email, entry in accounts.items():
    with httpx.Client(base_url=base, headers={"Origin": origin}, timeout=15) as client:
        response = client.post(
            "/auth/login", json={"email": email, "password": entry["contraseña"]}
        )
        assert response.status_code == 200
        assert client.get("/auth/me").json()["role"] == entry["codigo_rol"]
        roles.append(entry["codigo_rol"])
        if entry["codigo_rol"] == "VERIFIER":
            for path in ["article", "403"]:
                url = "https://article-hu08.example.org/" + path
                result = client.post(
                    "/contents/url/extract", json={"source_url": url}
                ).json()
                automatic = path == "article"
                assert result["status"] == ("READY" if automatic else "FAILED")
                raw = (
                    result["text"]
                    if automatic
                    else "TEXTO MANUAL DE PRUEBA HU-08: Perú."
                )
                saved = client.post(
                    "/contents/url",
                    json={
                        "source_url": url,
                        "raw_text": raw,
                        "text_origin": "AUTOMATIC" if automatic else "MANUAL",
                        "extraction_receipt": result.get("extraction_receipt"),
                        "idempotency_key": str(uuid4()),
                    },
                )
                assert saved.status_code == 201
                record = saved.json()
                recovered = client.get("/contents/" + record["content_id"]).json()
                assert (
                    recovered["raw_text"] == raw
                    and recovered["source_url"] == url
                    and recovered["analysis_status"] == "PENDING"
                )
                records.append(
                    {
                        key: recovered[key]
                        for key in (
                            "content_id",
                            "analysis_id",
                            "text_origin",
                            "extraction_status",
                            "analysis_status",
                        )
                    }
                )
        assert client.post("/auth/logout").status_code == 204
        assert client.get("/auth/me").status_code == 401
report = {
    "verified_at": datetime.now(UTC).isoformat(),
    "scope": "ISOLATED DEMO on 18082/5175; not main database",
    "roles_verified": roles,
    "controlled_real_https_and_pg": records,
    "passwords_or_tokens_in_report": False,
}
(PROJECT_ROOT / "docs/evidencias/hu08-demo-verification.json").write_text(
    json.dumps(report, indent=2) + "\n", encoding="utf-8"
)
print(
    "Demo aislada: cuatro cuentas verificadas, HTTPS real, fallback manual y lectura PostgreSQL PENDING."
)
