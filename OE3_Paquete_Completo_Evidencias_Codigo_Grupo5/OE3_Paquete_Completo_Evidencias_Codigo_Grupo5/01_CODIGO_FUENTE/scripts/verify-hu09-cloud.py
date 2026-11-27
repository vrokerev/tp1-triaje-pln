"""Explicit cloud-only HU-09 proof using existing SDK/API and an isolated retained schema.

No resource provisioning, permission changes, deletion or inference. Safe default is BLOCKED.
Connection string is accepted solely via private process environment, never arguments.
"""

import hashlib
import json
import os
import re
import secrets
import sys
from datetime import UTC, datetime
from uuid import uuid4

from alembic import command
from alembic.config import Config
from app.auth.security import hash_password
from app.contents.storage import ObjectStore
from app.core.config import PROJECT_ROOT, load_settings
from app.database import build_engine
from app.main import create_app
from app.models import Analysis, Content, User
from azure.storage.blob import BlobClient
from fastapi.testclient import TestClient
from pydantic import SecretStr
from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url
from sqlalchemy.orm import Session
from test_foundry_environment import isolate_foundry


def main():
    evidence = PROJECT_ROOT / "docs/evidencias/integral-hu09-cloud.json"
    if "--execute-authorized-cloud" not in sys.argv:
        if (
            evidence.exists()
            and json.loads(evidence.read_text())["status"] == "VERIFIED"
        ):
            print("Evidencia cloud anterior conservada; no se ejecutó otra operación.")
            return
        evidence.write_text(
            json.dumps(
                {
                    "status": "BLOCKED_NO_STORAGE_ACCOUNT",
                    "checked_at": datetime.now(UTC).isoformat(),
                    "owner_confirmed_no_storage": True,
                    "cloud_uploads": 0,
                    "real_foundry_calls": 0,
                },
                indent=2,
            )
            + "\n"
        )
        print(
            "HU-09 cloud pendiente: titular confirmó que no existe Storage. Sin gasto ni cambios cloud."
        )
        return
    connection = os.environ.get("HU09_CLOUD_CONNECTION_STRING", "")
    account = os.environ.get("HU09_CLOUD_ACCOUNT", "")
    container = os.environ.get("HU09_CLOUD_CONTAINER", "")
    if (
        not re.fullmatch(r"[a-z0-9]{3,24}", account)
        or not re.fullmatch(r"[a-z0-9-]{3,63}", container)
        or not connection
    ):
        raise ValueError("Private cloud configuration required")
    isolate_foundry()
    settings = load_settings().model_copy(
        update={
            "blob_connection_string": SecretStr(connection),
            "blob_container": container,
        }
    )
    store = ObjectStore(settings)
    if store.service.url.rstrip("/") != f"https://{account}.blob.core.windows.net":
        raise ValueError("Expected public Azure HTTPS account endpoint")
    # Must exist and be private BEFORE creating any DB schema or uploading anything.
    props = store.service.get_container_client(container).get_container_properties()
    if props.get("public_access"):
        raise ValueError("Private container required")
    manifest_path = PROJECT_ROOT / ".local/hu09-cloud-case.json"
    if manifest_path.exists():
        raise ValueError(
            "Existing cloud attempt retained; inspect it without automatic repeat"
        )
    schema = "tp1_cloud_hu09_" + uuid4().hex
    manifest_path.write_text(
        json.dumps(
            {
                "schema": schema,
                "account": account,
                "container": container,
                "started_at": datetime.now(UTC).isoformat(),
            }
        )
    )
    admin = build_engine(settings)
    with admin.begin() as db:
        db.execute(text(f'CREATE SCHEMA "{schema}"'))
    url = make_url(settings.database_url.get_secret_value()).update_query_dict(
        {"options": f"-csearch_path={schema}"}
    )
    settings = settings.model_copy(
        update={"database_url": SecretStr(url.render_as_string(hide_password=False))}
    )
    engine = create_engine(
        settings.database_url.get_secret_value(), hide_parameters=True
    )
    try:
        with engine.begin() as db:
            cfg = Config(str(PROJECT_ROOT / "backend/alembic.ini"))
            cfg.attributes["connection"] = db
            command.upgrade(cfg, "head")
        password = secrets.token_urlsafe(32)
        with Session(engine) as db:
            db.add(
                User(
                    email="cloud-proof@tp1.invalid",
                    role="VERIFIER",
                    password_hash=hash_password(password),
                    is_demo=True,
                )
            )
            db.add(
                User(
                    email="cloud-other@tp1.invalid",
                    role="VERIFIER",
                    password_hash=hash_password(password),
                    is_demo=True,
                )
            )
            db.commit()
        app = create_app(settings)
        checks = []
        with TestClient(app, headers={"Origin": "http://127.0.0.1:5173"}) as client:
            assert (
                client.post(
                    "/api/v1/auth/login",
                    json={"email": "cloud-proof@tp1.invalid", "password": password},
                ).status_code
                == 200
            )
            for name in ("prueba-texto.pdf", "prueba-texto.png"):
                original = PROJECT_ROOT / "docs/material-prueba/hu09" / name
                data = original.read_bytes()
                digest = hashlib.sha256(data).hexdigest()
                reply = client.post(
                    "/api/v1/contents/file",
                    files={"file": (name, data)},
                    data={"idempotency_key": str(uuid4())},
                )
                assert reply.status_code == 201
                result = reply.json()
                cid = result["content_id"]
                with Session(engine) as db:
                    content = db.get(Content, cid)
                    analysis = db.get(Analysis, result["analysis_id"])
                    reference = content.storage_uri
                    assert (
                        content.file_sha256 == digest
                        and analysis.formal_code == result["analysis_code"]
                    )
                assert app.state.object_store.read(reference, len(data), digest) == data
                download = client.get(f"/api/v1/contents/{cid}/file")
                assert download.status_code == 200 and download.content == data
                assert (
                    client.get(f"/api/v1/contents/{cid}").json()["file_sha256"]
                    == digest
                )
                blob_url = app.state.object_store.blob(reference).url.split("?")[0]
                anonymous = BlobClient.from_blob_url(blob_url, retry_total=0)
                from azure.core.exceptions import HttpResponseError

                try:
                    anonymous.download_blob().readall()
                    raise AssertionError("Anonymous access unexpectedly allowed")
                except HttpResponseError as error:
                    assert error.status_code in (401, 403, 404)
                finally:
                    anonymous.close()
                assert client.post("/api/v1/auth/logout").status_code == 204
                assert client.get(f"/api/v1/contents/{cid}/file").status_code == 401
                assert (
                    client.post(
                        "/api/v1/auth/login",
                        json={"email": "cloud-other@tp1.invalid", "password": password},
                    ).status_code
                    == 200
                )
                assert client.get(f"/api/v1/contents/{cid}/file").status_code == 404
                assert client.post("/api/v1/auth/logout").status_code == 204
                assert (
                    client.post(
                        "/api/v1/auth/login",
                        json={"email": "cloud-proof@tp1.invalid", "password": password},
                    ).status_code
                    == 200
                )
                checks.append(
                    {
                        "analysis_id": result["analysis_id"],
                        "analysis_code": result["analysis_code"],
                        "content_id": cid,
                        "filename": name,
                        "sha256": digest,
                        "download_hash_matches": True,
                        "anonymous_denied": True,
                        "other_verifier_denied": True,
                    }
                )
            assert client.post("/api/v1/auth/logout").status_code == 204
        assert (
            not store.service.get_container_client(container)
            .get_container_properties()
            .get("public_access")
        )
        evidence.write_text(
            json.dumps(
                {
                    "status": "VERIFIED",
                    "verified_at": datetime.now(UTC).isoformat(),
                    "account": account,
                    "container": container,
                    "https": True,
                    "private": True,
                    "isolated_schema": schema,
                    "files": checks,
                    "real_foundry_calls": 0,
                    "historical_references_changed": False,
                },
                indent=2,
            )
            + "\n"
        )
        print(
            "Azure Blob auténtico: dos archivos ficticios, SDK/API/PostgreSQL y permisos verificados."
        )
    finally:
        engine.dispose()
        admin.dispose()
        store.service.close()


if __name__ == "__main__":
    try:
        main()
    except Exception:  # noqa: BLE001 -- Never expose credentials or SDK bodies.
        raise SystemExit(
            "Prueba cloud no completada. Se conserva cualquier intento; revisar configuración privada sin publicar secretos."
        ) from None
