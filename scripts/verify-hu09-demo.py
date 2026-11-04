"""Idempotent fictional demo records through main API, real SQL and private object read-back."""

import hashlib
import json
from datetime import UTC, datetime
from uuid import NAMESPACE_URL, uuid5

import httpx
from app.contents.storage import ObjectStore
from app.core.config import PROJECT_ROOT, load_settings
from app.database import build_engine
from app.demo_credentials import FILENAME, read_private_accounts
from app.models import Analysis, Content
from sqlalchemy.orm import Session

settings = load_settings()
if settings.environment != "development":
    raise SystemExit("Ejecutar exclusivamente en desarrollo local")
accounts = read_private_accounts(PROJECT_ROOT / "docs/local" / FILENAME)
email, entry = next(
    (email, entry)
    for email, entry in accounts.items()
    if entry["codigo_rol"] == "VERIFIER"
)
folder = PROJECT_ROOT / "docs/material-prueba/hu09"
engine = build_engine(settings)
store = ObjectStore(settings)
report = []
try:
    with httpx.Client(
        base_url="http://127.0.0.1:18080/api/v1",
        headers={"Origin": "http://127.0.0.1:5173"},
        timeout=60,
    ) as client:
        assert (
            client.post(
                "/auth/login", json={"email": email, "password": entry["contraseña"]}
            ).status_code
            == 200
        )
        user_id = client.get("/auth/me").json()["id"]
        try:
            for name, mime, status in [
                ("prueba-texto.pdf", "application/pdf", "READY"),
                (
                    "prueba-parrafos-tabla.docx",
                    "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                    "READY",
                ),
                ("prueba-texto.jpg", "image/jpeg", "READY"),
                ("prueba-texto.png", "image/png", "READY"),
                ("prueba-sin-texto.pdf", "application/pdf", "NO_TEXT"),
                ("prueba-imagen-sin-texto.png", "image/png", "NO_TEXT"),
            ]:
                data = (folder / name).read_bytes()
                digest = hashlib.sha256(data).hexdigest()
                key = str(
                    uuid5(
                        NAMESPACE_URL,
                        "tp1-hu09-demo:" + user_id + ":" + name + ":" + digest,
                    )
                )
                saved = client.post(
                    "/contents/file",
                    files={"file": (name, data, mime)},
                    data={"idempotency_key": key},
                )
                assert saved.status_code in {200, 201}, (
                    "No se pudo confirmar un adjunto demo"
                )
                record = saved.json()
                assert record["extraction_status"] == status
                download = client.get("/contents/" + record["content_id"] + "/file")
                assert download.status_code == 200 and download.content == data
                assert (
                    client.get("/contents/" + record["content_id"]).json()[
                        "file_sha256"
                    ]
                    == digest
                )
                with Session(engine) as session:
                    content = session.get(Content, record["content_id"])
                    case = session.get(Analysis, record["analysis_id"])
                    assert content.raw_text is None and content.file_sha256 == digest
                    assert (
                        store.read(content.storage_uri, content.size_bytes, digest)
                        == data
                    )
                    assert (
                        case.request_status == "PENDING"
                        and case.priority_score is None
                        and case.model_name is None
                    )
                report.append(
                    {
                        "fixture": name,
                        "content_id": record["content_id"],
                        "analysis_id": record["analysis_id"],
                        "extraction_status": status,
                        "bytes": len(data),
                        "sha256": digest,
                        "real_pg_and_azurite_readback": True,
                        "detail_url": "http://127.0.0.1:5173/contenidos/"
                        + record["content_id"],
                    }
                )
        finally:
            client.post("/auth/logout")
    output = {
        "verified_at": datetime.now(UTC).isoformat(),
        "scope": "Main local application; original fictional test files only",
        "storage": "Azurite real; Azure cloud NOT verified",
        "records": report,
    }
    (PROJECT_ROOT / "docs/evidencias/hu09-demo-verification.json").write_text(
        json.dumps(output, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    print(
        "HU-09: seis adjuntos ficticios verificados en aplicación principal, PostgreSQL y Azurite; descargas idénticas. Sin cambios de claves/roles."
    )
finally:
    engine.dispose()
