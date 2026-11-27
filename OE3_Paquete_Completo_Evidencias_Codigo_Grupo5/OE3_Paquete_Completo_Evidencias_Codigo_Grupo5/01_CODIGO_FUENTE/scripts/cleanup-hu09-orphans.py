"""Conservative, explicit HU-09 cleanup; dry-run by default. No deletion of referenced blobs."""

import re
import sys
from datetime import UTC, datetime, timedelta

from app.contents.storage import ObjectStore
from app.core.config import load_settings
from app.database import build_engine
from app.models import Content
from sqlalchemy import select, text
from sqlalchemy.orm import Session

settings = load_settings()
engine = build_engine(settings)
store = ObjectStore(settings)
cutoff = datetime.now(UTC) - timedelta(hours=24)
eligible = removed = 0
try:
    for blob in store.container().list_blobs(
        name_starts_with="hu09/", include=["metadata"]
    ):
        if (
            not re.fullmatch(r"hu09/[a-f0-9]{32}", blob.name)
            or blob.last_modified >= cutoff
            or blob.metadata.get("hu") != "09"
            or blob.metadata.get("scope") != store.scope
        ):
            continue
        try:
            lock = int(blob.metadata["lock_key"])
            if not 0 <= lock < 2**63 or not re.fullmatch(
                r"[a-f0-9]{32}", blob.metadata["nonce"]
            ):
                continue
        except (KeyError, ValueError):
            continue
        with Session(engine) as session:
            if not session.scalar(
                text("SELECT pg_try_advisory_xact_lock(:key)"), {"key": lock}
            ):
                continue
            reference = "blob://" + blob.name.split("/")[1]
            if (
                session.scalar(
                    select(Content.id).where(Content.storage_uri == reference)
                )
                is not None
            ):
                continue
            eligible += 1
            if "--apply" in sys.argv:
                removed += bool(store.remove_owned(reference, blob.metadata["nonce"]))
    print(
        f"HU-09: huérfanos propios elegibles (>24 h)={eligible}; eliminados={removed}; modo={'apply' if '--apply' in sys.argv else 'dry-run'}"
    )
finally:
    engine.dispose()
