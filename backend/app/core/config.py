from pathlib import Path
from typing import Literal

from pydantic import Field, SecretStr, field_validator, model_validator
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
    foundry_endpoint: SecretStr | None = None
    foundry_api_key: SecretStr | None = None
    foundry_deployment: str | None = Field(default=None, min_length=1, max_length=120)
    foundry_model: Literal["Phi-4-mini-instruct"] = "Phi-4-mini-instruct"
    foundry_consumption_approved: bool = False
    foundry_real_call_limit: int | None = Field(default=None, ge=1, le=2)
    foundry_additional_budget: (
        Literal["tp1-triage-v2", "tp1-triage-v3", "tp1-triage-v4", "tp1-interactive-10", "tp1-manual-5", "tp1-manual-5b", "tp1-manual-5c", "tp1-manual-5d", "tp1-manual-2e", "tp1-manual-2f", "tp1-manual-2026-11-07", "tp1-manual-2026-11-13", "tp1-manual-2026-11-14", "tp1-manual-2026-11-26", "tp1-manual-2026-11-29", "tp1-manual-2026-11-30", "tp1-semana-200"] | None
    ) = None
    foundry_additional_consumption_approved: bool = False
    foundry_context_tokens: int | None = Field(default=None, ge=8192, le=131072)
    foundry_deployment_max_output_tokens: int | None = Field(default=None, ge=1, le=131072)
    foundry_max_output_tokens: int = Field(default=512, ge=128, le=4096)
    foundry_timeout_seconds: float = Field(default=30, ge=1, le=60)
    foundry_response_format: Literal["text", "json_object", "json_schema"] = "text"
    foundry_max_concurrent: int = Field(default=2, ge=1, le=4)
    foundry_daily_request_limit: int = Field(default=10, ge=1, le=1000)

    @field_validator(
        "foundry_endpoint",
        "foundry_api_key",
        "foundry_deployment",
        "foundry_additional_budget",
        "foundry_real_call_limit",
        "foundry_context_tokens",
        "foundry_deployment_max_output_tokens",
        mode="before",
    )
    @classmethod
    def empty_foundry_value(cls, value):
        return None if value == "" else value

    @field_validator("foundry_endpoint")
    @classmethod
    def allowed_foundry_endpoint(cls, value):
        import re

        if value and not re.fullmatch(
            r"https://[a-zA-Z0-9-]+\.(?:services\.ai|openai)\.azure\.com/openai/v1/?",
            value.get_secret_value(),
        ):
            raise ValueError(
                "Use la URL base oficial v1 del recurso Foundry, sin query ni credenciales"
            )
        return value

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
    except Exception as exc:
        detail = ""
        if hasattr(exc, "errors"):
            fields = [
                f"{'.'.join(str(p) for p in err.get('loc', ()))} ({err.get('msg', '')})"
                for err in exc.errors()
            ]
            if fields:
                detail = f" Campos: {', '.join(fields)}."
        raise ConfigurationError(
            "Configuración inválida: revise DATABASE_URL y CORS_ORIGINS en .env o el entorno. "
            f"No se muestran valores sensibles.{detail}"
        ) from None
