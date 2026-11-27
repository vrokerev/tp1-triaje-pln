"""Controlled HU-13 demonstration, separate ports/schema. Original data never modified."""

import json
import os
import re
import socket
import subprocess
import sys
import time
from uuid import uuid4

from alembic import command
from alembic.config import Config
from app.core.config import PROJECT_ROOT, load_settings
from app.database import build_engine
from app.demo_credentials import FILENAME, read_private_accounts
from hu12_fixture import ProviderServer
from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url

root = PROJECT_ROOT
settings = load_settings()
if settings.environment != "development":
    raise SystemExit("Demostración exclusivamente local")
accounts = read_private_accounts(root / "docs/local" / FILENAME)
if len(accounts) != 4:
    raise SystemExit(
        "Se requiere el archivo privado existente con las cuatro cuentas; no se modifica"
    )
for port in (18084, 5176):
    with socket.socket() as check:
        check.bind(("127.0.0.1", port))
# Reuse the identified demo. A fresh installation gets a new isolated schema, never a fake preservation baseline.
manifest_path = root / ".local/hu13-demo-runtime.json"
manifest_path.parent.mkdir(parents=True, exist_ok=True)
baseline_path = root / ".local/hu13-demo-preservation.json"
fresh = not manifest_path.exists() and not baseline_path.exists()
if manifest_path.exists():
    manifest = json.loads(manifest_path.read_text())
elif baseline_path.exists():
    manifest = {
        "schema": json.loads(baseline_path.read_text())["schema"],
        "blob_container": "hu13-demo-" + uuid4().hex,
    }
else:
    manifest = {
        "schema": "tp1_demo_hu12_" + uuid4().hex,
        "blob_container": "hu13-demo-" + uuid4().hex,
    }
schema = manifest["schema"]
if not re.fullmatch(r"tp1_demo_hu12_[a-f0-9]{32}", schema):
    raise SystemExit("Esquema de demo no autorizado")
admin = build_engine(settings)
children = []
flags = subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0
with admin.begin() as connection:
    exists = connection.scalar(
        text("SELECT 1 FROM pg_namespace WHERE nspname=:schema"), {"schema": schema}
    )
    if fresh:
        assert not exists
        connection.execute(text(f'CREATE SCHEMA "{schema}"'))
    elif not exists:
        raise SystemExit(
            "Falta el esquema conservado. No se recrea ni se borran datos automáticamente."
        )
manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
url = make_url(settings.database_url.get_secret_value()).update_query_dict(
    {"options": f"-csearch_path={schema}"}
)
engine = create_engine(url, hide_parameters=True)
try:
    with engine.begin() as connection:
        config = Config(str(root / "backend/alembic.ini"))
        config.attributes["connection"] = connection
        command.upgrade(config, "head")
    if fresh:
        from app.auth.security import hash_password
        from app.models import User
        from sqlalchemy.orm import Session

        with Session(engine) as session:
            session.add_all(
                [
                    User(
                        email=email,
                        role=entry["codigo_rol"],
                        password_hash=hash_password(entry["contraseña"]),
                        is_active=True,
                        is_demo=True,
                    )
                    for email, entry in accounts.items()
                ]
            )
            session.commit()
    with ProviderServer() as fixtures:
        env = dict(
            os.environ,
            DATABASE_URL=url.render_as_string(hide_password=False),
            ENVIRONMENT="test",
            CORS_ORIGINS='["http://127.0.0.1:5176"]',
            VITE_API_BASE_URL="http://127.0.0.1:18084",
            HU12_PROVIDER_PORT=str(fixtures.port),
            FOUNDRY_ENDPOINT="https://controlled.services.ai.azure.com/openai/v1/",
            FOUNDRY_API_KEY=__import__("secrets").token_urlsafe(32),
            FOUNDRY_DEPLOYMENT="phi-controlled-demo",
            FOUNDRY_CONSUMPTION_APPROVED="true",
            FOUNDRY_CONTEXT_TOKENS="131072",
            FOUNDRY_DEPLOYMENT_MAX_OUTPUT_TOKENS="4096",
            FOUNDRY_DAILY_REQUEST_LIMIT="20",
            BLOB_CONTAINER=manifest["blob_container"],
        )
        commands = [
            (
                [
                    sys.executable,
                    "-m",
                    "uvicorn",
                    "scripts.hu12_test_app:create_app",
                    "--factory",
                    "--host",
                    "127.0.0.1",
                    "--port",
                    "18084",
                    "--no-access-log",
                ],
                root,
            ),
            (
                [
                    str(root / ".tools/node-v24.22.1-win-x64/node.exe"),
                    str(root / "frontend/node_modules/vite/bin/vite.js"),
                    "--host",
                    "127.0.0.1",
                    "--port",
                    "5176",
                    "--strictPort",
                ],
                root / "frontend",
            ),
        ]
        for arguments, cwd in commands:
            children.append(
                subprocess.Popen(
                    arguments,
                    cwd=cwd,
                    env=env,
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                    creationflags=flags,
                )
            )
        print("DEMO AISLADA HU-13: http://127.0.0.1:5176/ingresar", flush=True)
        print(
            "Mismas cuentas y casos de la demo anterior, conservados en su esquema aislado.",
            flush=True,
        )
        print(
            "PROVEEDOR HTTP CONTROLADO. No hay llamadas ni inferencias de Microsoft Foundry.",
            flush=True,
        )
        print(
            "Marcadores controlados: HU13_HIGH, HU13_MEDIUM, HU13_LOW, HU13_EMPTY, HU13_SCORE_BAD, HU13_PRIORITY_BAD, HU13_MISSING, HU13_NOT_JSON, HU13_TYPES, HU13_MALICIOUS.",
            flush=True,
        )
        print(
            "Ctrl+C detiene procesos propios. El esquema y los objetos de la demo se conservan.",
            flush=True,
        )
        while all(child.poll() is None for child in children):
            time.sleep(0.5)
        raise SystemExit(
            "Un servicio aislado se detuvo; compruebe puertos 5176 y 18084"
        )
except KeyboardInterrupt:
    print("Demostración finalizada.")
finally:
    for child in reversed(children):
        if child.poll() is None:
            child.terminate()
            try:
                child.wait(timeout=5)
            except subprocess.TimeoutExpired:
                child.kill()
                child.wait()
    engine.dispose()
    admin.dispose()
