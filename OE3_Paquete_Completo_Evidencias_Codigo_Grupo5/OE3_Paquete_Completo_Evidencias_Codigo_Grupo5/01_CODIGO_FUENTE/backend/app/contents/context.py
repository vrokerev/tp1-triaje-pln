"""HU-10 optional, independent context values. Never infer identity/source metadata."""

from pydantic import BaseModel, ConfigDict, Field, field_validator

CONTEXT_LIMITS = {
    "context_origin": 1000,
    "context_author": 300,
    "context_channel": 300,
    "context_reason": 2000,
}


class ContentContextInput(BaseModel):
    model_config = ConfigDict(extra="forbid", hide_input_in_errors=True)
    context_origin: str | None = Field(default=None, strict=True, max_length=1000)
    context_author: str | None = Field(default=None, strict=True, max_length=300)
    context_channel: str | None = Field(default=None, strict=True, max_length=300)
    context_reason: str | None = Field(default=None, strict=True, max_length=2000)

    @field_validator(*CONTEXT_LIMITS)
    @classmethod
    def valid_context(cls, value):
        if value is None:
            return None
        if "\x00" in value:
            raise ValueError("El contexto no admite caracteres nulos")
        try:
            value.encode("utf-8")
        except UnicodeError:
            raise ValueError("El contexto requiere Unicode válido") from None
        return value if value.strip() else None


def context_values(value=None):
    return ContentContextInput.model_validate(value or {}).model_dump()


def context_matches(content, values):
    return all(getattr(content, field) == value for field, value in values.items())
