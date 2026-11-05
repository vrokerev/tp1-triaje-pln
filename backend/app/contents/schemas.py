from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.contents.context import ContentContextInput
from app.inference.priority import PriorityPresentation
from app.inference.score import ScorePresentation

MAX_TEXT_CHARACTERS = 100_000


class TextInput(ContentContextInput):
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


class ContentRecord(PriorityPresentation, ScorePresentation):
    content_id: UUID
    analysis_id: UUID
    created_by: UUID
    raw_text: str
    created_at: datetime
    analysis_status: str
    analysis_code: str
    analysis_created_at: datetime
    source_url: str | None = None
    text_origin: str | None = None
    extraction_status: str = "NOT_REQUESTED"
    content_type: str = "TEXT"
    extracted_text: str | None = None
    extraction_message: str | None = None
    original_filename: str | None = None
    mime_type: str | None = None
    size_bytes: int | None = None
    file_sha256: str | None = None
    context_origin: str | None = None
    context_author: str | None = None
    context_channel: str | None = None
    context_reason: str | None = None


class RegistrationResult(ContentRecord):
    replayed: bool


class AnalysisReference(PriorityPresentation, ScorePresentation):
    content_id: UUID
    analysis_id: UUID
    analysis_code: str
    analysis_created_at: datetime
    analysis_status: str
    content_type: str


class UrlInput(BaseModel):
    model_config = ConfigDict(extra="forbid", hide_input_in_errors=True)
    source_url: str = Field(strict=True, min_length=1, max_length=4096)

    @field_validator("source_url")
    @classmethod
    def valid_url(cls, value):
        from app.contents.extraction import validate_url

        validate_url(value)
        return value


class UrlRegistration(TextInput, UrlInput):
    text_origin: Literal["MANUAL", "AUTOMATIC"]
    extraction_receipt: str | None = Field(default=None, max_length=100)


class ExtractionResult(BaseModel):
    status: Literal["READY", "NO_TEXT", "FAILED"]
    message: str
    text: str | None = None
    extraction_receipt: str | None = None
