from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel


class InferenceState(BaseModel):
    analysis_id: UUID
    analysis_code: str
    analysis_created_at: datetime
    request_status: str
    transport_status: str
    integration_ready: bool
    provider_mode: str
    can_run: bool
    model_name: str | None
    prompt_version: str | None
    started_at: datetime | None
    response_received_at: datetime | None
    error_code: str | None
    message: str
    metadata: dict | None
    result_available: bool


class TechnicalResult(InferenceState):
    unvalidated_output: str
    normalized: Literal[False]
