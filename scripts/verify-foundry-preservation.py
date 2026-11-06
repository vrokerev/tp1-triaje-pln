"""Hash original columns only: additive migration must not alter any existing value."""

import hashlib
import json
import sys
from datetime import UTC, datetime

from app.core.config import PROJECT_ROOT, load_settings
from app.database import build_engine
from app.demo_credentials import FILENAME
from sqlalchemy import MetaData, select

baseline = PROJECT_ROOT / ".local/foundry-real-preservation.json"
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
    from dotenv import dotenv_values
    values = {k:v for k,v in dotenv_values(PROJECT_ROOT / ".env").items() if not k.startswith("FOUNDRY_")}
    assert hashlib.sha256(json.dumps(values,sort_keys=True).encode()).hexdigest() == (PROJECT_ROOT / ".local/foundry-nonfoundry-config.sha256").read_text()
    snapshot["credentials"] = hashlib.sha256(
        (PROJECT_ROOT / "docs/local" / FILENAME).read_bytes()
    ).hexdigest()
    if "--capture" in sys.argv and before is None:
        baseline.write_text(json.dumps(snapshot), encoding="utf-8")
        print("Firmas originales HU-15 capturadas en archivo local excluido de Git.")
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
        report = {
            "verified_at": datetime.now(UTC).isoformat(),
            "original_columns_and_rows_unchanged": True,
            "private_credentials_file_unchanged": True,
            "non_foundry_runtime_configuration_unchanged": True,
            "foundry_configuration_changed_intentionally": True,
            "original_row_counts": {
                name: len(entry["rows"])
                for name, entry in before.items()
                if name != "credentials"
            },
            "excluded_mutable_tables": ["auth_sessions", "alembic_version"],
            "method": "SHA-256 of each original row across all pre-migration columns; comparison against private pre-migration baseline",
        }
        (
            PROJECT_ROOT / "docs/evidencias/foundry-real-preservation-verification.json"
        ).write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
finally:
    engine.dispose()
