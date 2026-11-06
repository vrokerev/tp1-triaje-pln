import re
from uuid import uuid4

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, text

from app.core.config import PROJECT_ROOT, load_settings
from app.database import build_engine


@pytest.fixture(scope="session")
def pg_engine():
    """Migración real en esquema aislado; nunca borra tablas del esquema de aplicación."""
    settings = load_settings()
    admin = build_engine(settings)
    schema = "tp1_test_" + uuid4().hex
    assert re.fullmatch(r"tp1_test_[0-9a-f]{32}", schema)
    with admin.begin() as connection:
        connection.execute(text(f'CREATE SCHEMA "{schema}"'))
    engine = create_engine(
        settings.database_url.get_secret_value(),
        hide_parameters=True,
        pool_pre_ping=True,
        connect_args={"options": f"-csearch_path={schema}", "connect_timeout": 5},
    )
    try:
        config = Config(str(PROJECT_ROOT / "backend/alembic.ini"))
        with engine.begin() as connection:
            config.attributes["connection"] = connection
            command.upgrade(config, "head")
        yield engine
    finally:
        engine.dispose()
        with admin.begin() as connection:
            # El nombre proviene exclusivamente del UUID generado por esta fixture.
            connection.execute(text(f'DROP SCHEMA "{schema}" CASCADE'))
        admin.dispose()


def pytest_configure(config):
    # Before collection: real .env keys must never become test client/provider settings.
    from scripts.test_foundry_environment import isolate_foundry

    isolate_foundry()
