"""Controlled HU-08 demonstration, separate ports/schema. Original data never modified."""

import os
import subprocess
import sys
import time
from uuid import uuid4

from alembic import command
from alembic.config import Config
from app.auth.security import hash_password
from app.core.config import PROJECT_ROOT, load_settings
from app.database import build_engine
from app.demo_credentials import FILENAME, read_private_accounts
from app.models import User
from hu08_fixture import FixtureServers
from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url
from sqlalchemy.orm import Session

root = PROJECT_ROOT
settings = load_settings()
if settings.environment != "development":
    raise SystemExit("Demostración exclusivamente local")
accounts = read_private_accounts(root / "docs/local" / FILENAME)
if len(accounts) != 4:
    raise SystemExit(
        "Se requiere el archivo privado existente con las cuatro cuentas; no se modifica"
    )
schema = "tp1_demo_hu08_" + uuid4().hex
admin = build_engine(settings)
children = []
flags = subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0
with admin.begin() as connection:
    connection.execute(text(f'CREATE SCHEMA "{schema}"'))
url = make_url(settings.database_url.get_secret_value()).update_query_dict(
    {"options": f"-csearch_path={schema}"}
)
engine = create_engine(url, hide_parameters=True)
try:
    with engine.begin() as connection:
        config = Config(str(root / "backend/alembic.ini"))
        config.attributes["connection"] = connection
        command.upgrade(config, "head")
    with Session(engine) as session:
        # Existing passwords read in memory only; hashes independent of the main users.
        for email, entry in accounts.items():
            session.add(
                User(
                    email=email,
                    role=entry["codigo_rol"],
                    password_hash=hash_password(entry["contraseña"]),
                    is_active=True,
                    is_demo=True,
                )
            )
        session.commit()
    with FixtureServers() as fixtures:
        env = dict(
            os.environ,
            DATABASE_URL=url.render_as_string(hide_password=False),
            ENVIRONMENT="test",
            CORS_ORIGINS='["http://127.0.0.1:5175"]',
            VITE_API_BASE_URL="http://127.0.0.1:18082",
            HU08_HTTP_PORT=str(fixtures.http.server_port),
            HU08_HTTPS_PORT=str(fixtures.https.server_port),
            HU08_CA_FILE=str(fixtures.ca_file),
        )
        commands = [
            (
                [
                    sys.executable,
                    "-m",
                    "uvicorn",
                    "scripts.hu08_test_app:create_app",
                    "--factory",
                    "--host",
                    "127.0.0.1",
                    "--port",
                    "18082",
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
                    "5175",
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
        print("DEMO AISLADA HU-08: http://127.0.0.1:5175/ingresar", flush=True)
        print(
            "Mismas credenciales del archivo privado. Contenido y usuarios son copias de prueba.",
            flush=True,
        )
        print("HTTPS controlado: https://article-hu08.example.org/article", flush=True)
        print("Fallback controlado: https://article-hu08.example.org/403", flush=True)
        print(
            "Ctrl+C detiene la demo y elimina solo su esquema temporal propio.",
            flush=True,
        )
        while all(child.poll() is None for child in children):
            time.sleep(0.5)
        raise SystemExit(
            "Un servicio aislado se detuvo; compruebe puertos 5175 y 18082"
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
    with admin.begin() as connection:
        connection.execute(text(f'DROP SCHEMA "{schema}" CASCADE'))
    admin.dispose()
