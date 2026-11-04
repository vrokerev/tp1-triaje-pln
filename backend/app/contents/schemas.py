from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator

MAX_TEXT_CHARACTERS = 100_000


class TextInput(BaseModel):
    model_config = ConfigDict(extra="forbid", hide_input_in_errors=True)
    raw_text: str = Field(strict=True, min_length=1, max_length=MAX_TEXT_CHARACTERS)
    idempotency_key: UUID

    @field_validator("raw_text")
    @classmethod
    def valid_text(cls, value: str):
        if not value.strip() or "\x00" in value:
            raise ValueError("Ingrese texto no vacío y sin caracteres nulos")
        try:
            value.encode("utf-8")
        except UnicodeEncodeError:
            raise ValueError("El texto debe contener Unicode válido") from None
        return value  # Sin trim, normalización ni ejecución de HTML.


class ContentRecord(BaseModel):
    content_id: UUID
    analysis_id: UUID
    created_by: UUID
    raw_text: str
    created_at: datetime
    analysis_status: str


class RegistrationResult(ContentRecord):
    replayed: bool
