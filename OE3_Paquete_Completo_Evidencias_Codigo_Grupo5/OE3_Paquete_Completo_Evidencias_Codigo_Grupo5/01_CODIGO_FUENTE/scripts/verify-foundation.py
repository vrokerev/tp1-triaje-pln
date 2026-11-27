"""Evidencia reproducible de servicios y esquema; no crea datos ni expone secretos."""

import hashlib
import json
import platform
import subprocess
from datetime import datetime
from importlib.metadata import version
from pathlib import Path
from urllib.request import urlopen
from zoneinfo import ZoneInfo

from app.core.config import load_settings
from app.database import build_engine
from sqlalchemy import inspect, text

root = Path(__file__).resolve().parents[1]
evidence_dir = root / "docs/evidencias"
evidence_dir.mkdir(exist_ok=True)
engine = build_engine(load_settings())
try:
    with engine.connect() as connection:
        database = {
            "version": connection.scalar(text("SELECT version()")),
            "revision": connection.scalar(
                text("SELECT version_num FROM alembic_version")
            ),
            "select_one": connection.scalar(text("SELECT 1")),
        }
        database["demo_accounts"] = [
            dict(row)
            for row in connection.execute(
                text(
                    "SELECT email, role, is_active, is_demo, "
                    "password_hash LIKE '$argon2id$%' AS argon2id "
                    "FROM users WHERE is_demo = true AND email IN "
                    "('demo.verificador@tp1.invalid','demo.editor@tp1.invalid','demo.admin@tp1.invalid','demo.editor2@tp1.invalid') "
                    "ORDER BY email"
                )
            ).mappings()
        ]
    inspector = inspect(engine)
    database["tables"] = {
        name: {
            "primary_key": inspector.get_pk_constraint(name)["constrained_columns"],
            "foreign_keys": len(inspector.get_foreign_keys(name)),
            "checks": len(inspector.get_check_constraints(name)),
        }
        for name in sorted(inspector.get_table_names())
        if name != "alembic_version"
    }
finally:
    engine.dispose()

endpoints = {}
for url in [
    "http://127.0.0.1:18080/health",
    "http://127.0.0.1:18080/health/ready",
    "http://127.0.0.1:5173",
]:
    with urlopen(url, timeout=10) as response:
        body = response.read().decode("utf-8")
        endpoints[url] = {"http_status": response.status}
        if "/health" in url:
            endpoints[url]["body"] = json.loads(body)
        else:
            endpoints[url]["contains_react_entry"] = "/src/main.tsx" in body

baseline = json.loads(
    (evidence_dir / "contexto-original.sha256.json").read_text(encoding="utf-8")
)
unchanged = all(
    hashlib.sha256((root / item["path"]).read_bytes()).hexdigest() == item["sha256"]
    for item in baseline
)
assert unchanged, "Hay cambios en Contexto; revisar antes de declarar aceptación."
assert len(database["tables"]) == 9
assert {
    "users",
    "contents",
    "analyses",
    "risk_indicators",
    "analysis_assignments",
    "feedbacks",
    "feedback_responses",
    "audit_logs",
    "auth_sessions",
} == set(database["tables"])
assert database["revision"] == "0008_indicator_order"
assert endpoints["http://127.0.0.1:18080/health/ready"]["body"]["status"] == "ready"

package = json.loads((root / "frontend/package-lock.json").read_text(encoding="utf-8"))
node = root / ".tools/node-v24.22.1-win-x64/node.exe"
result = {
    "verified_at": datetime.now(ZoneInfo("America/Bogota")).isoformat(),
    "scope": [
        "HU-01",
        "HU-02",
        "HU-03",
        "HU-04",
        "HU-05",
        "HU-06",
        "HU-07",
        "HU-08",
        "HU-09",
        "HU-10",
        "HU-11",
        "HU-12",
        "HU-13",
        "HU-14",
        "HU-15",
    ],
    "hu06_status": "partial: visual shell implemented; future business scenarios pending",
    "python": platform.python_version(),
    "node": subprocess.check_output([str(node), "--version"], text=True).strip(),
    "backend_packages": {
        p: version(p)
        for p in [
            "fastapi",
            "uvicorn",
            "SQLAlchemy",
            "alembic",
            "psycopg",
            "pydantic",
            "pydantic-settings",
            "pytest",
            "azure-storage-blob",
            "argon2-cffi",
        ]
    },
    "frontend_packages": {
        p: package["packages"]["node_modules/" + p]["version"]
        for p in [
            "react",
            "react-dom",
            "vite",
            "typescript",
            "vitest",
            "@playwright/test",
            "react-router-dom",
        ]
    },
    "postgresql": database,
    "endpoints": endpoints,
    "contexto_files_verified": len(baseline),
    "contexto_unchanged": unchanged,
    "test_data_policy": "Integración con datos controlados en esquemas/objetos efímeros reales; no datos periodísticos ni persistencia simulada.",
}
(evidence_dir / "verificacion-servicios.json").write_text(
    json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
)
print(
    "Verificación real OK: API/frontend HTTP 200, PostgreSQL migrado, nueve tablas y Contexto intacto."
)
