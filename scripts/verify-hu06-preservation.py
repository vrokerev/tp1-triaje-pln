"""Firma privada de datos existentes; las comprobaciones de sesión sí crean/revocan sesiones."""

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
    with engine.connect() as connection:
        signatures = {}
        for name, table in metadata.tables.items():
            if name in {"auth_sessions", "alembic_version"}:
                continue
            rows = [
                dict(row)
                for row in connection.execute(
                    select(table).order_by(table.c.id)
                ).mappings()
            ]
            signatures[name] = hashlib.sha256(
                json.dumps(rows, default=str, sort_keys=True).encode()
            ).hexdigest()
    signatures["private_credentials_file"] = hashlib.sha256(
        (PROJECT_ROOT / "docs/local" / FILENAME).read_bytes()
    ).hexdigest()
    baseline = PROJECT_ROOT / ".local/hu06-preservation.json"
    if "--capture" in sys.argv and not baseline.exists():
        baseline.write_text(json.dumps(signatures, sort_keys=True), encoding="utf-8")
        print("Firma inicial capturada sin mostrar datos privados.")
    else:
        assert signatures == json.loads(baseline.read_text(encoding="utf-8")), (
            "Los datos o credenciales existentes cambiaron"
        )
        print(
            "Conservación HU-06 verificada: usuarios, relaciones, datos previos y archivo de credenciales intactos."
        )
finally:
    engine.dispose()
