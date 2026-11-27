"""Idempotent fictional HU-10 demo through main API + new SQL reads + real blob readback."""

import hashlib
import json
from datetime import UTC, datetime
from uuid import NAMESPACE_URL, uuid5

import httpx
from app.contents.context import CONTEXT_LIMITS, ContentContextInput
from app.contents.storage import ObjectStore
from app.core.config import PROJECT_ROOT, load_settings
from app.database import build_engine
from app.demo_credentials import FILENAME, read_private_accounts
from app.models import Analysis, Content
from sqlalchemy.orm import Session

settings = load_settings()
if settings.environment != "development":
    raise SystemExit("Demostración exclusivamente en desarrollo local")
accounts = read_private_accounts(PROJECT_ROOT / "docs/local" / FILENAME)
email, account = next(
    (email, account)
    for email, account in accounts.items()
    if account["codigo_rol"] == "VERIFIER"
)
context = {
    "context_origin": " Fuente ficticia de demostración HU-10. ",
    "context_author": "Equipo de prueba ficticio HU-10",
    "context_channel": "Canal de prueba libre",
    "context_reason": "Comprobar conservación de contexto.\nNo es una noticia verificada ni un resultado de PLN.",
}
examples = [
    ("texto-completo", "/contents/text", context),
    ("enlace-manual", "/contents/url", context),
    ("archivo-pdf", "/contents/file", context),
    ("texto-opcional", "/contents/text", {}),
    (
        "texto-parcial",
        "/contents/text",
        {key: context[key] for key in ("context_origin", "context_reason")},
    ),
]
raw = (PROJECT_ROOT / "docs/material-prueba/hu09/prueba-texto.pdf").read_bytes()
engine = build_engine(settings)
store = ObjectStore(settings)
evidence = []
try:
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
        user_id = client.get("/auth/me").json()["id"]
        try:
            for label, endpoint, values in examples:
                key = str(
                    uuid5(
                        NAMESPACE_URL,
                        json.dumps(
                            [
                                "tp1-hu10-demo",
                                user_id,
                                label,
                                values,
                                hashlib.sha256(raw).hexdigest()
                                if endpoint.endswith("file")
                                else "",
                            ],
                            sort_keys=True,
                        ),
                    )
                )
                data = {
                    "raw_text": "TEXTO FICTICIO DE DEMOSTRACIÓN HU-10. No es una noticia verificada.",
                    "idempotency_key": key,
                    **values,
                }
                if endpoint.endswith("url"):
                    data.update(
                        source_url="https://ejemplo-hu10.invalid/fuente",
                        text_origin="MANUAL",
                    )
                if endpoint.endswith("file"):
                    result = client.post(
                        endpoint,
                        files={"file": ("prueba-texto.pdf", raw, "application/pdf")},
                        data={
                            "idempotency_key": key,
                            "context_json": json.dumps(values),
                        },
                    )
                else:
                    result = client.post(endpoint, json=data)
                assert result.status_code in {200, 201}, (
                    "No se pudo confirmar el caso ficticio HU-10"
                )
                saved = result.json()
                recovered = client.get("/contents/" + saved["content_id"]).json()
                expected = ContentContextInput(**values).model_dump()
                assert all(
                    recovered[field] == value for field, value in expected.items()
                )
                with Session(engine) as session:
                    content = session.get(Content, saved["content_id"])
                    case = session.get(Analysis, saved["analysis_id"])
                    assert all(
                        getattr(content, field) == value
                        for field, value in expected.items()
                    )
                    assert (
                        case.content_id == content.id
                        and case.request_status == "PENDING"
                        and case.priority_score is None
                        and case.model_name is None
                    )
                    if endpoint.endswith("file"):
                        assert content.file_sha256 == hashlib.sha256(raw).hexdigest()
                        assert (
                            store.read(
                                content.storage_uri,
                                content.size_bytes,
                                content.file_sha256,
                            )
                            == raw
                        )
                        assert (
                            client.get(
                                "/contents/" + saved["content_id"] + "/file"
                            ).content
                            == raw
                        )
                evidence.append(
                    {
                        "fixture": label,
                        "content_id": saved["content_id"],
                        "analysis_id": saved["analysis_id"],
                        "context_columns_verified": list(CONTEXT_LIMITS),
                        "empty_columns": [
                            field for field, value in expected.items() if value is None
                        ],
                        "real_pg": True,
                        "real_azurite_download_verified": endpoint.endswith("file"),
                        "detail_url": "http://127.0.0.1:5173/contenidos/"
                        + saved["content_id"],
                    }
                )
        finally:
            client.post("/auth/logout")
    report = {
        "verified_at": datetime.now(UTC).isoformat(),
        "scope": "main local application; five fictional idempotent HU-10 cases",
        "records": evidence,
        "azure_cloud_verified": False,
    }
    (PROJECT_ROOT / "docs/evidencias/hu10-demo-verification.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(
        "HU-10: cinco casos ficticios verificados en PostgreSQL, contexto completo/parcial/ausente y PDF descargado idéntico desde Azurite."
    )
finally:
    engine.dispose()
