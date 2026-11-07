"""E2E HU-03/04 contra PostgreSQL real, esquema/servidores propios y claves en memoria."""

import json
import os
import secrets
import socket
import subprocess
import sys
import time
import xml.etree.ElementTree as ET
from pathlib import Path
from urllib.request import urlopen
from uuid import uuid4

from alembic import command
from alembic.config import Config
from app.core.config import load_settings
from app.database import build_engine
from app.demo_accounts import DEMO_ACCOUNTS, prepare_accounts
from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url

root = Path(__file__).resolve().parents[1]
runner_lock = socket.socket()
try:
    runner_lock.bind(("127.0.0.1", 18083))
except OSError:
    runner_lock.close()
    raise SystemExit(
        "Otra suite E2E usa los puertos compartidos; ejecute los runners secuencialmente."
    ) from None
is_admin = "--admin" in sys.argv
is_supervision = "--supervision" in sys.argv
is_responsive = "--responsive" in sys.argv
is_text = "--text" in sys.argv
is_url = "--url" in sys.argv
is_file = "--file" in sys.argv
is_context = "--context" in sys.argv
is_identity = "--identity" in sys.argv
is_score = "--score" in sys.argv
is_collections = "--collections" in sys.argv
is_priority = "--priority" in sys.argv
is_normalization = "--normalization" in sys.argv
is_inference = (
    "--inference" in sys.argv
    or is_normalization
    or is_priority
    or is_score
    or is_collections
)
provider_fixture = None
fixtures = None
config_file = (
    "tests/playwright.collections.config.ts"
    if is_collections
    else "tests/playwright.score.config.ts"
    if is_score
    else "tests/playwright.priority.config.ts"
    if is_priority
    else "tests/playwright.normalization.config.ts"
    if is_normalization
    else "tests/playwright.inference.config.ts"
    if is_inference
    else "tests/playwright.identity.config.ts"
    if is_identity
    else "tests/playwright.context.config.ts"
    if is_context
    else "tests/playwright.file.config.ts"
    if is_file
    else "tests/playwright.url.config.ts"
    if is_url
    else "tests/playwright.text.config.ts"
    if is_text
    else "tests/playwright.responsive.config.ts"
    if is_responsive
    else "tests/playwright.supervision.config.ts"
    if is_supervision
    else "tests/playwright.admin.config.ts"
    if is_admin
    else "tests/playwright.auth.config.ts"
)
from test_foundry_environment import isolate_foundry

isolate_foundry()
settings = load_settings()
if settings.environment != "development":
    raise RuntimeError("Ejecutar exclusivamente en entorno local de desarrollo")
schema = "tp1_test_e2e_" + uuid4().hex
admin = build_engine(settings)
with admin.begin() as connection:
    connection.execute(text(f'CREATE SCHEMA "{schema}"'))
url = make_url(settings.database_url.get_secret_value()).update_query_dict(
    {"options": f"-csearch_path={schema}"}
)
engine = create_engine(url, hide_parameters=True)
children = []
node = root / ".tools/node-v24.22.1-win-x64/node.exe"
flags = subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0


def wait(url):
    deadline = time.monotonic() + 30
    while time.monotonic() < deadline:
        try:
            with urlopen(url, timeout=2) as response:
                if response.status == 200:
                    return
        except OSError:
            time.sleep(0.2)
    raise RuntimeError("El servicio aislado de pruebas no inició a tiempo")


try:
    with engine.begin() as connection:
        config = Config(str(root / "backend/alembic.ini"))
        config.attributes["connection"] = connection
        command.upgrade(config, "head")
    passwords = {email: secrets.token_urlsafe(24) for email in DEMO_ACCOUNTS.values()}
    prepare_accounts(engine, passwords.__getitem__)
    if (
        is_supervision
        or is_responsive
        or is_text
        or is_url
        or is_file
        or is_context
        or is_identity
        or is_inference
    ):
        from app.auth.security import hash_password
        from app.models import User
        from sqlalchemy.orm import Session

        email = (
            "demo.verificador2@tp1.invalid"
            if (
                is_text
                or is_url
                or is_file
                or is_context
                or is_identity
                or is_inference
            )
            else "demo.editor2@tp1.invalid"
        )
        passwords[email] = secrets.token_urlsafe(24)
        with Session(engine) as session:
            session.add(
                User(
                    email=email,
                    role="VERIFIER"
                    if (
                        is_text
                        or is_url
                        or is_file
                        or is_context
                        or is_identity
                        or is_inference
                    )
                    else "SUPERVISOR",
                    is_demo=True,
                    is_active=True,
                    password_hash=hash_password(passwords[email]),
                )
            )
            session.commit()
        if is_responsive:
            with Session(engine) as session:
                session.add(
                    User(
                        email="verificador-"
                        + "l" * 80
                        + "@"
                        + "organizacion" * 9
                        + ".invalid",
                        role="VERIFIER",
                        is_demo=True,
                        is_active=False,
                        password_hash=hash_password(secrets.token_urlsafe(24)),
                    )
                )
                session.commit()
    env = dict(
        os.environ,
        BLOB_CONTAINER="hu09-e2e-" + uuid4().hex,
        DATABASE_URL=url.render_as_string(hide_password=False),
        ENVIRONMENT="test",
        CORS_ORIGINS='["http://127.0.0.1:5174"]',
        VITE_API_BASE_URL="http://127.0.0.1:18081",
        AUTH_E2E_BASE_URL="http://127.0.0.1:5174",
        PLAYWRIGHT_BROWSERS_PATH=str(root / ".local/playwright"),
    )
    env["AUTH_E2E_CREDENTIALS"] = json.dumps(
        {
            role: {"email": email, "password": passwords[email]}
            for role, email in DEMO_ACCOUNTS.items()
        }
    )
    if (
        is_supervision
        or is_responsive
        or is_text
        or is_url
        or is_file
        or is_context
        or is_identity
        or is_inference
    ):
        entries = json.loads(env["AUTH_E2E_CREDENTIALS"])
        entries[
            "VERIFIER2"
            if (
                is_text
                or is_url
                or is_file
                or is_context
                or is_identity
                or is_inference
            )
            else "SUPERVISOR2"
        ] = {
            "email": email,
            "password": passwords[email],
        }
        env["AUTH_E2E_CREDENTIALS"] = json.dumps(entries)
    if is_normalization:
        from app.models import Analysis, Content
        from hu12_fixture import normalization_output

        legacy = {}
        with Session(engine) as session:
            owner = session.scalar(
                __import__("sqlalchemy")
                .select(User)
                .where(User.email == DEMO_ACCOUNTS["VERIFIER"])
            )
            for width in (360, 390, 768, 1280, 1440):
                raw = "TEXTO FICTICIO HISTÓRICO HU13_HIGH para normalización local."
                item = Content(created_by=owner.id, content_type="TEXT", raw_text=raw)
                session.add(item)
                session.flush()
                case_id = uuid4()
                session.add(
                    Analysis(
                        id=case_id,
                        code="controlled-legacy/" + case_id.hex,
                        idempotency_key=uuid4(),
                        content_id=item.id,
                        requested_by=owner.id,
                        request_status="REQUESTED",
                        inference_status="RESPONSE_RECEIVED",
                        provider_name="CONTROLLED_PROVIDER_TEST",
                        model_name="Phi-4-mini-instruct",
                        prompt_version="tp1-triage-v1",
                        provider_response={"content": normalization_output(raw)},
                        provider_metadata={"provider_mode": "CONTROLLED_PROVIDER_TEST"},
                    )
                )
                legacy[str(width)] = str(item.id)
            session.commit()
        env["HU13_LEGACY_CONTENTS"] = json.dumps(legacy)
    if is_url or is_context or is_identity or is_inference:
        from hu08_fixture import FixtureServers

        fixtures = FixtureServers().__enter__()
        env.update(
            HU08_HTTP_PORT=str(fixtures.http.server_port),
            HU08_HTTPS_PORT=str(fixtures.https.server_port),
            HU08_CA_FILE=str(fixtures.ca_file),
        )
    if is_inference:
        from hu12_fixture import ProviderServer

        provider_fixture = ProviderServer().__enter__()
        env.update(
            HU12_PROVIDER_PORT=str(provider_fixture.port),
            FOUNDRY_ENDPOINT="https://controlled.services.ai.azure.com/openai/v1/",
            FOUNDRY_API_KEY=secrets.token_urlsafe(32),
            FOUNDRY_DEPLOYMENT="phi-controlled-deployment",
            FOUNDRY_CONSUMPTION_APPROVED="true",
            FOUNDRY_CONTEXT_TOKENS="131072",
            FOUNDRY_DEPLOYMENT_MAX_OUTPUT_TOKENS="4096",
            FOUNDRY_DAILY_REQUEST_LIMIT="100",
        )
    api = subprocess.Popen(
        [
            sys.executable,
            "-m",
            "uvicorn",
            "scripts.hu12_test_app:create_app"
            if is_inference
            else "scripts.hu08_test_app:create_app"
            if (is_url or is_context or is_identity or is_inference)
            else "app.main:create_app",
            "--factory",
            "--host",
            "127.0.0.1",
            "--port",
            "18081",
            "--no-access-log",
        ],
        cwd=root,
        env=env,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        creationflags=flags,
    )
    children.append(api)
    front = subprocess.Popen(
        [
            str(node),
            str(root / "frontend/node_modules/vite/bin/vite.js"),
            "--host",
            "127.0.0.1",
            "--port",
            "5174",
            "--strictPort",
        ],
        cwd=root / "frontend",
        env=env,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        creationflags=flags,
    )
    children.append(front)
    wait("http://127.0.0.1:18081/health/ready")
    wait("http://127.0.0.1:5174")
    result = subprocess.run(
        [
            str(node),
            str(root / "frontend/node_modules/@playwright/test/cli.js"),
            "test",
            "--config",
            config_file,
        ],
        cwd=root,
        env=env,
        creationflags=flags,
        check=False,
    )
    exit_code = result.returncode
    report = root / (
        "docs/evidencias/integral-collections-e2e-tests.xml"
        if is_collections
        else "docs/evidencias/hu15-e2e-tests.xml"
        if is_score
        else "docs/evidencias/hu14-e2e-tests.xml"
        if is_priority
        else "docs/evidencias/hu13-e2e-tests.xml"
        if is_normalization
        else "docs/evidencias/hu12-e2e-tests.xml"
        if is_inference
        else "docs/evidencias/hu11-e2e-tests.xml"
        if is_identity
        else "docs/evidencias/hu10-e2e-tests.xml"
        if is_context
        else "docs/evidencias/hu09-e2e-tests.xml"
        if is_file
        else "docs/evidencias/hu08-e2e-tests.xml"
        if is_url
        else "docs/evidencias/hu07-e2e-tests.xml"
        if is_text
        else "docs/evidencias/hu06-e2e-tests.xml"
        if is_responsive
        else "docs/evidencias/hu05-e2e-tests.xml"
        if is_supervision
        else "docs/evidencias/hu04-e2e-tests.xml"
        if is_admin
        else "docs/evidencias/hu03-e2e-tests.xml"
    )
    if report.exists():
        # Sanitizar también un eventual mensaje de fallo del runner de pruebas.
        content = report.read_text(encoding="utf-8")
        for password in passwords.values():
            content = content.replace(password, "[REDACTED]")
        report.write_text(content, encoding="utf-8")
        summary = ET.fromstring(content)
        print(
            f"E2E: {summary.get('tests')} pruebas; {summary.get('failures')} fallos; {summary.get('errors')} errores."
        )
finally:
    for child in reversed(children):
        child.terminate()
        try:
            child.wait(timeout=5)
        except subprocess.TimeoutExpired:
            child.kill()
            child.wait()
    if provider_fixture:
        provider_fixture.__exit__(None, None, None)
    if fixtures:
        fixtures.__exit__(None, None, None)
    if (is_file or is_context or is_identity or is_inference) and "env" in globals():
        from app.contents.storage import ObjectStore
        from app.core.config import Settings
        from azure.core.exceptions import ResourceNotFoundError

        store = ObjectStore(Settings(blob_container=env["BLOB_CONTAINER"]))
        try:
            store.service.get_container_client(env["BLOB_CONTAINER"]).delete_container()
        except ResourceNotFoundError:
            pass
    engine.dispose()
    with admin.begin() as connection:
        connection.execute(text(f'DROP SCHEMA "{schema}" CASCADE'))
    admin.dispose()
    runner_lock.close()
sys.exit(exit_code)
