"""Private object adapter using official Azure SDK for both Azurite and cloud."""

import hashlib
from datetime import UTC, datetime

from azure.core import MatchConditions
from azure.core.exceptions import ResourceExistsError, ResourceNotFoundError
from azure.storage.blob import BlobServiceClient, ContentSettings
from sqlalchemy.engine import make_url


class ObjectStore:
    def __init__(self, settings):
        secret = (
            settings.blob_connection_string
            if settings.environment == "production"
            else (settings.blob_connection_string or settings.azurite_connection_string)
        )
        namespace = (
            make_url(settings.database_url.get_secret_value())
            .set(password=None)
            .render_as_string(hide_password=True)
        )
        self.scope = hashlib.sha256(namespace.encode()).hexdigest()
        self.container_name = settings.blob_container
        self.service = None
        if secret:
            self.service = BlobServiceClient.from_connection_string(
                secret.get_secret_value(),
                api_version="2026-06-06",
                retry_total=0,
                connection_timeout=3,
                read_timeout=5,
                max_single_get_size=1024 * 1024,
                max_chunk_get_size=1024 * 1024,
                use_env_settings=False,
            )
            if settings.environment == "production" and not self.service.url.startswith("https://"):
                raise ValueError("El almacenamiento de producción requiere HTTPS")

    def container(self):
        if self.service is None:
            raise OSError("Object storage unavailable")
        container = self.service.get_container_client(self.container_name)
        try:
            container.create_container(public_access=None)
        except ResourceExistsError:
            pass
        if container.get_container_properties().get("public_access"):
            raise OSError("Private container required")
        return container

    def blob(self, reference):
        # References contain no URLs or container names; never fetch a user-provided path.
        from uuid import UUID

        if not reference.startswith("blob://"):
            raise ValueError("Invalid internal reference")
        value = reference.removeprefix("blob://")
        if UUID(value).hex != value:
            raise ValueError("Invalid internal reference")
        return self.container().get_blob_client("hu09/" + value)

    def upload(self, reference, data, mime, digest, nonce, lock_key):
        blob = self.blob(reference)
        blob.upload_blob(
            data,
            overwrite=False,
            blob_type="BlockBlob",
            validate_content=True,
            max_concurrency=1,
            metadata={
                "hu": "09",
                "scope": self.scope,
                "sha256": digest,
                "nonce": nonce,
                "lock_key": str(lock_key),
                "created_at": datetime.now(UTC).isoformat(),
            },
            content_settings=ContentSettings(content_type=mime),
        )
        self.read(
            reference, len(data), digest
        )  # Actual read-back, not metadata-only persistence claim.

    def read(self, reference, size, digest):
        blob = self.blob(reference)
        properties = blob.get_blob_properties()
        if properties.size != size:
            raise OSError("Object size mismatch")
        data = bytearray()
        for chunk in blob.download_blob(max_concurrency=1).chunks():
            data.extend(chunk)
            if len(data) > size:
                raise OSError("Object size mismatch")
        if len(data) != size or hashlib.sha256(data).hexdigest() != digest:
            raise OSError("Object integrity mismatch")
        return bytes(data)

    def remove_owned(self, reference, nonce):
        blob = self.blob(reference)
        try:
            properties = blob.get_blob_properties()
            if (
                properties.metadata.get("nonce") != nonce
                or properties.metadata.get("hu") != "09"
                or properties.metadata.get("scope") != self.scope
            ):
                return False
            blob.delete_blob(etag=properties.etag, match_condition=MatchConditions.IfNotModified)
            return True
        except ResourceNotFoundError:
            return False
