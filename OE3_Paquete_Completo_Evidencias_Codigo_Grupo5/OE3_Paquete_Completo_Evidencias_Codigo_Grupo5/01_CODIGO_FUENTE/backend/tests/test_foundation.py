import os
import subprocess
import sys

from fastapi.testclient import TestClient
from pydantic import SecretStr

from app.core.config import PROJECT_ROOT, Settings
from app.main import create_app


def test_health_starts_without_business_endpoints():
    settings = Settings(database_url=SecretStr("postgresql+psycopg://local:local@127.0.0.1:1/test"))
    with TestClient(create_app(settings)) as client:
        assert client.get("/health").json() == {
            "status": "ok",
            "service": "tp1-api",
            "version": "0.1.0",
        }
        assert client.get("/health/ready").status_code == 503
        paths = set(client.get("/openapi.json").json()["paths"])
        assert {"/health", "/health/ready"}.issubset(paths)
        assert not any("/register" in path or "/supervisors" in path for path in paths)
        operations = client.get("/openapi.json").json()["paths"]
        assert set(operations["/api/v1/users"]) == {"get"}
        assert set(operations["/api/v1/users/{user_id}/role"]) == {"patch"}


def test_incomplete_configuration_is_safe():
    # Invalidar explícitamente la variable sin tocar el .env privado de trabajo.
    env = dict(os.environ, DATABASE_URL="", PYTHONUTF8="1")
    result = subprocess.run(
        [sys.executable, "-c", "from app.main import create_app; create_app()"],
        env=env,
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=False,
    )
    assert result.returncode != 0
    assert "Configuración inválida" in result.stderr
    assert "postgresql+psycopg://" not in result.stderr


def test_invalid_configuration_does_not_echo_credentials():
    env = dict(os.environ, DATABASE_URL="invalid://secret-that-must-not-appear", PYTHONUTF8="1")
    result = subprocess.run(
        [sys.executable, "-c", "from app.main import create_app; create_app()"],
        env=env,
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=False,
    )
    assert result.returncode != 0
    assert "secret-that-must-not-appear" not in result.stderr


def test_repository_separation_and_examples():
    for relative in ["frontend/src", "backend/app", "docs", "tests/e2e"]:
        assert (PROJECT_ROOT / relative).is_dir()
    assert (PROJECT_ROOT / "README.md").is_file()
    example = (PROJECT_ROOT / ".env.example").read_text(encoding="utf-8")
    assert "POSTGRES_PASSWORD=\n" in example
    assert "DATABASE_URL=\n" in example
