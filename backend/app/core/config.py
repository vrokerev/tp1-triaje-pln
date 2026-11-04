from pathlib import Path
from typing import Literal

from pydantic import SecretStr, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy.engine import make_url

PROJECT_ROOT = Path(__file__).resolve().parents[3]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=PROJECT_ROOT / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
        hide_input_in_errors=True,
    )
    database_url: SecretStr
    environment: Literal["development", "test", "production"] = "development"
    session_cookie_secure: bool = False
    session_cookie_samesite: Literal["strict", "lax", "none"] = "strict"
    session_ttl_minutes: int = 60
    link_receipt_secret: SecretStr | None = None
    azurite_connection_string: SecretStr | None = None
    blob_connection_string: SecretStr | None = None
    blob_container: str = "tp1-uploads"
    file_max_bytes: int = 10 * 1024 * 1024

    @field_validator("blob_connection_string", "azurite_connection_string", mode="before")
    @classmethod
    def optional_storage_secret(cls, value):
        return None if value == "" else value

    @field_validator("file_max_bytes")
    @classmethod
    def file_limit(cls, value):
        if not 1024 <= value <= 20 * 1024 * 1024:
            raise ValueError("El límite de archivo debe estar entre 1 KiB y 20 MiB")
        return value

    @field_validator("blob_container")
    @classmethod
    def container_name(cls, value):
        import re

        if not re.fullmatch(r"[a-z0-9](?:[a-z0-9-]{1,61})[a-z0-9]", value) or "--" in value:
            raise ValueError("Nombre de contenedor inválido")
        return value

    @field_validator("link_receipt_secret", mode="before")
    @classmethod
    def valid_receipt_secret(cls, value):
        if value in (None, ""):
            return None
        raw = value.get_secret_value() if isinstance(value, SecretStr) else value
        if len(raw) < 32:
            raise ValueError("LINK_RECEIPT_SECRET requiere al menos 32 caracteres")
        return value

    cors_origins: list[str] = ["http://127.0.0.1:5173", "http://localhost:5173"]

    @model_validator(mode="after")
    def secure_deployment(self):
        if (
            self.environment == "production" or self.session_cookie_samesite == "none"
        ) and not self.session_cookie_secure:
            raise ValueError("El despliegue requiere cookies Secure y HTTPS")
        return self

    @field_validator("session_ttl_minutes")
    @classmethod
    def valid_ttl(cls, value: int) -> int:
        if not 1 <= value <= 480:
            raise ValueError("Duración de sesión fuera del límite permitido")
        return value

    @field_validator("database_url")
    @classmethod
    def valid_database_url(cls, value: SecretStr) -> SecretStr:
        try:
            url = make_url(value.get_secret_value())
            if url.drivername != "postgresql+psycopg" or not url.host or not url.database:
                raise ValueError
        except Exception:
            raise ValueError(
                "DATABASE_URL debe usar PostgreSQL con psycopg y contener host/base"
            ) from None
        return value


class ConfigurationError(RuntimeError):
    """Error público sin valores privados."""


def load_settings() -> Settings:
    try:
        return Settings()
    except Exception:
        raise ConfigurationError(
            "Configuración inválida: revise DATABASE_URL y CORS_ORIGINS en .env o el entorno. "
            "No se muestran valores sensibles."
        ) from None
