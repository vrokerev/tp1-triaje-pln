import base64
import os
from uuid import uuid4

import pytest
from azure.storage.blob import BlobServiceClient, ContentSettings
from dotenv import dotenv_values
from sqlalchemy.orm import Session

from app.core.config import PROJECT_ROOT
from app.models import Content, User


@pytest.mark.integration
@pytest.mark.storage
def test_object_stored_in_azurite_and_only_reference_in_postgresql(pg_engine):
    config = dotenv_values(PROJECT_ROOT / ".env")
    connection_string = os.environ.get("AZURITE_CONNECTION_STRING") or config.get(
        "AZURITE_CONNECTION_STRING"
    )
    assert connection_string, "Configure Azurite con scripts/setup-local.ps1"
    container_name = "hu02-test-" + uuid4().hex
    data = base64.b64decode(
        "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+a5iEAAAAASUVORK5CYII="
    )
    # Azurite 3.37 soporta 2026-06-06; no omitir su comprobación de versión.
    with BlobServiceClient.from_connection_string(
        connection_string, api_version="2026-06-06"
    ) as service:
        container = service.create_container(container_name)
        try:
            blob = container.get_blob_client("hu02-evidence.png")
            blob.upload_blob(data, content_settings=ContentSettings(content_type="image/png"))
            assert blob.download_blob().readall() == data
            properties = blob.get_blob_properties()
            assert properties.size == len(data)
            with Session(pg_engine) as session:
                user = User(
                    email=f"object-{uuid4().hex}@example.invalid",
                    password_hash="disabled-test-account",
                    role="VERIFIER",
                    is_active=False,
                )
                session.add(user)
                session.flush()
                content = Content(
                    created_by=user.id,
                    content_type="IMAGE",
                    storage_uri=blob.url,
                    mime_type="image/png",
                    original_filename="hu02-evidence.png",
                    size_bytes=len(data),
                )
                session.add(content)
                session.flush()
                content_id = content.id
                session.commit()
            pg_engine.dispose()
            with Session(pg_engine) as session:
                saved = session.get(Content, content_id)
                assert saved.storage_uri == blob.url and saved.size_bytes == properties.size
                assert saved.raw_text is None and saved.extracted_text is None
                assert saved.storage_uri.startswith("http://127.0.0.1:10000/")
                print(
                    f"HU-02 E3: objeto real en Azurite ({properties.size} bytes), content_id={content_id}, referencia leída tras commit"
                )
        finally:
            # Solo el contenedor efímero creado por esta prueba, nunca objetos de usuario.
            container.delete_container()
