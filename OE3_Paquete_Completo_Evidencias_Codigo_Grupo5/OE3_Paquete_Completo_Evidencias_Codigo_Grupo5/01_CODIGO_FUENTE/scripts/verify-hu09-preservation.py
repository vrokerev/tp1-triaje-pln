"""Hash original columns only: additive migration must not alter any existing value."""

import hashlib
import json
import sys

from app.core.config import PROJECT_ROOT, load_settings
from app.database import build_engine
from app.demo_credentials import FILENAME
from sqlalchemy import MetaData, select

baseline = PROJECT_ROOT / ".local/hu09-preservation.json"
before = json.loads(baseline.read_text()) if baseline.exists() else None
engine = build_engine(load_settings())
try:
    metadata = MetaData()
    metadata.reflect(bind=engine)
    snapshot = {}
    with engine.connect() as connection:
        for name, table in metadata.tables.items():
            if name in {"auth_sessions", "alembic_version"}:
                continue
            columns = before[name]["columns"] if before else list(table.columns.keys())
            rows = {
                str(row["id"]): hashlib.sha256(
                    json.dumps(dict(row), default=str, sort_keys=True).encode()
                ).hexdigest()
                for row in connection.execute(
                    select(*(table.c[column] for column in columns))
                ).mappings()
            }
            snapshot[name] = {"columns": columns, "rows": rows}
    snapshot["credentials"] = hashlib.sha256(
        (PROJECT_ROOT / "docs/local" / FILENAME).read_bytes()
    ).hexdigest()
    if "--capture" in sys.argv and before is None:
        baseline.write_text(json.dumps(snapshot), encoding="utf-8")
        print("Firmas originales HU-08 capturadas en archivo local excluido de Git.")
    else:
        assert before and before["credentials"] == snapshot["credentials"]
        for name, entry in before.items():
            if name != "credentials":
                assert all(
                    snapshot[name]["rows"].get(key) == value
                    for key, value in entry["rows"].items()
                )
        print(
            "Datos preexistentes, cuentas, roles, relaciones y archivo privado conservados."
        )
finally:
    engine.dispose()
