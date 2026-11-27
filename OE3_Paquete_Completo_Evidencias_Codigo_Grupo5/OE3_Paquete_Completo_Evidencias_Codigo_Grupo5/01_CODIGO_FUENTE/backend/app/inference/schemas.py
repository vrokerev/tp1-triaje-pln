from datetime import datetime
from typing import Literal
from uuid import UUID

from app.inference.normalization import Indicator, Level
from app.inference.priority import PriorityPresentation
from app.inference.score import ScorePresentation, ScoreValue


class InferenceState(PriorityPresentation, ScorePresentation):
    requires_human_review: Literal[True]
    application_status: Literal["PENDING", "PROCESSING", "ANALYZED", "MANUAL_REVIEW_REQUIRED"]
    content_id: UUID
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
    normalization_status: str
    normalization_schema_version: str | None
    normalization_error_code: str | None
    normalization_message: str
    normalized_at: datetime | None
    normalized_result_available: bool
    can_normalize: bool
    can_retry: bool


class TechnicalResult(InferenceState):
    unvalidated_output: str
    normalized: Literal[False]


class NormalizedResult(PriorityPresentation, ScorePresentation):
    requires_human_review: Literal[True]
    analysis_id: UUID
    content_id: UUID
    analysis_code: str
    analysis_created_at: datetime
    normalization_status: Literal["VALID"]
    request_status: str
    schema_version: str
    normalized_at: datetime
    source_sha256: str
    provider_mode: str
    priority_level: Level
    priority_label: Literal["Alta", "Media", "Baja"]
    priority_score: ScoreValue
    indicators: list[Indicator]
    explanation: str
    model_name: str
    prompt_version: str
