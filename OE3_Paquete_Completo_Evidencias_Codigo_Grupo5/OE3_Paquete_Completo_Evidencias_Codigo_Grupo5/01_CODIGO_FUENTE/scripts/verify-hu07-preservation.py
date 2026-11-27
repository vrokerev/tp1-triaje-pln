"""Compara registros preexistentes y credenciales; permite nuevas altas legítimas de contenido."""

import hashlib
import json
import sys

from app.core.config import PROJECT_ROOT, load_settings
from app.database import build_engine
from app.demo_credentials import FILENAME
from sqlalchemy import MetaData, select

engine = build_engine(load_settings())
try:
    metadata = MetaData()
    metadata.reflect(bind=engine)
    snapshot = {}
    with engine.connect() as connection:
        for name, table in metadata.tables.items():
            if name in {"auth_sessions", "alembic_version"}:
                continue
            snapshot[name] = {
                str(row["id"]): hashlib.sha256(
                    json.dumps(dict(row), default=str, sort_keys=True).encode()
                ).hexdigest()
                for row in connection.execute(select(table)).mappings()
            }
    snapshot["credentials_file"] = hashlib.sha256(
        (PROJECT_ROOT / "docs/local" / FILENAME).read_bytes()
    ).hexdigest()
    baseline = PROJECT_ROOT / ".local/hu07-preservation.json"
    if "--capture" in sys.argv and not baseline.exists():
        baseline.write_text(json.dumps(snapshot, sort_keys=True), encoding="utf-8")
        print("Firmas HU-07 capturadas sin exponer contenidos ni credenciales.")
    else:
        before = json.loads(baseline.read_text(encoding="utf-8"))
        assert before["credentials_file"] == snapshot["credentials_file"], (
            "Las credenciales cambiaron"
        )
        for name, rows in before.items():
            if name != "credentials_file":
                assert all(
                    snapshot[name].get(key) == digest for key, digest in rows.items()
                ), "Un registro preexistente cambió"
        print(
            "HU-07: cuentas, roles, relaciones, credenciales y registros preexistentes conservados."
        )
finally:
    engine.dispose()
