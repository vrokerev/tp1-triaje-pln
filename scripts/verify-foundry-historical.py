"""Historical identity stability and actual existing object readback; no writes to user rows."""

import json
import re
from datetime import UTC, datetime

from app.contents.storage import ObjectStore
from app.core.config import PROJECT_ROOT, load_settings
from app.database import build_engine
from app.models import Analysis, Content
from sqlalchemy import select
from sqlalchemy.orm import Session

settings = load_settings()
if settings.environment != "development":
    raise SystemExit("Verificación histórica exclusivamente local")
baseline = json.loads(
    (PROJECT_ROOT / ".local/foundry-real-preservation.json").read_text(encoding="utf-8")
)
ids = list(baseline["analyses"]["rows"])
engine = build_engine(settings)
store = ObjectStore(settings)
identities = {}
objects = 0
try:
    with Session(engine) as session:
        cases = session.scalars(select(Analysis).where(Analysis.id.in_(ids))).all()
        assert len(cases) == len(ids)
        for case in cases:
            assert re.fullmatch(r"AN-[0-9]{12}", case.formal_code)
            assert case.normalization_status is None
            content = session.get(Content, case.content_id)
            assert content is not None and case.requested_by == content.created_by
            identities[str(case.id)] = {
                "code": case.formal_code,
                "created_at": case.created_at.astimezone(UTC).isoformat(),
            }
            if content.storage_uri is not None and content.file_sha256 is not None:
                store.read(content.storage_uri, content.size_bytes, content.file_sha256)
                objects += 1
        assert len({entry["code"] for entry in identities.values()}) == len(identities)
    path = PROJECT_ROOT / ".local/foundry-historical-identities.json"
    if path.exists():
        assert json.loads(path.read_text(encoding="utf-8")) == identities
    else:
        path.write_text(json.dumps(identities, sort_keys=True), encoding="utf-8")
    report = {
        "verified_at": datetime.now(UTC).isoformat(),
        "historical_cases_preserved": len(ids),
        "formal_codes": sorted(entry["code"] for entry in identities.values()),
        "original_uuid_and_relations_preserved": True,
        "original_columns_hash_check": "run verify-hu15-preservation.py",
        "actual_existing_objects_read_and_hash_verified": objects,
        "scope": "local PostgreSQL + Azurite, Azure cloud NOT verified",
    }
    (PROJECT_ROOT / "docs/evidencias/foundry-real-migration-verification.json").write_text(
        json.dumps(report, indent=2) + "\n", encoding="utf-8"
    )
    print(
        f"Foundry real: {len(ids)} análisis históricos con identidad estable; {objects} objetos previos recuperados y hash verificado."
    )
finally:
    engine.dispose()
