"""Persistencia HU-02, sesiones HU-03 y auditoría de roles HU-04."""

from datetime import datetime
from uuid import UUID, uuid4

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
    func,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class Identity:
    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )


class User(Identity, Base):
    __tablename__ = "users"
    __table_args__ = (
        CheckConstraint("role IN ('VERIFIER','SUPERVISOR','ADMIN')", name="role_domain"),
        CheckConstraint("supervisor_id IS NULL OR supervisor_id <> id", name="not_own_supervisor"),
        CheckConstraint(
            "length(btrim(email)) > 0 AND email = lower(btrim(email))", name="email_normalized"
        ),
        CheckConstraint("length(btrim(password_hash)) > 0", name="hash_not_empty"),
    )
    email: Mapped[str] = mapped_column(String(320), unique=True)
    password_hash: Mapped[str] = mapped_column(String(512))
    role: Mapped[str] = mapped_column(String(20))
    supervisor_id: Mapped[UUID | None] = mapped_column(
        ForeignKey("users.id", ondelete="RESTRICT"), index=True
    )
    is_active: Mapped[bool] = mapped_column(server_default=text("true"))
    is_demo: Mapped[bool] = mapped_column(server_default=text("false"))
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )


class Content(Identity, Base):
    __tablename__ = "contents"
    __table_args__ = (
        CheckConstraint("content_type IN ('TEXT','URL','FILE','IMAGE')", name="type_domain"),
        CheckConstraint("size_bytes IS NULL OR size_bytes >= 0", name="nonnegative_size"),
        CheckConstraint(
            "file_sha256 IS NULL OR file_sha256 ~ '^[0-9a-f]{64}$'", name="file_hash_domain"
        ),
        CheckConstraint(
            "content_type <> 'TEXT' OR (raw_text IS NOT NULL AND length(btrim(raw_text)) > 0)",
            name="text_not_empty",
        ),
        CheckConstraint("content_type <> 'URL' OR source_url IS NOT NULL", name="url_required"),
        CheckConstraint(
            "text_origin IS NULL OR text_origin IN ('MANUAL','AUTOMATIC')",
            name="text_origin_domain",
        ),
        CheckConstraint(
            "extraction_status IN ('NOT_REQUESTED','READY','NO_TEXT','FAILED')",
            name="extraction_domain",
        ),
        CheckConstraint(
            "storage_uri IS NULL OR (length(btrim(storage_uri)) > 0 AND mime_type IS NOT NULL "
            "AND original_filename IS NOT NULL AND size_bytes IS NOT NULL)",
            name="object_metadata",
        ),
    )
    created_by: Mapped[UUID] = mapped_column(
        ForeignKey("users.id", ondelete="RESTRICT"), index=True
    )
    content_type: Mapped[str] = mapped_column(String(12))
    raw_text: Mapped[str | None] = mapped_column(Text)
    extracted_text: Mapped[str | None] = mapped_column(Text)
    source_url: Mapped[str | None] = mapped_column(Text)
    text_origin: Mapped[str | None] = mapped_column(String(16))
    storage_uri: Mapped[str | None] = mapped_column(Text)
    mime_type: Mapped[str | None] = mapped_column(String(120))
    original_filename: Mapped[str | None] = mapped_column(String(255))
    size_bytes: Mapped[int | None] = mapped_column(Integer)
    file_sha256: Mapped[str | None] = mapped_column(String(64))
    extraction_message: Mapped[str | None] = mapped_column(String(240))
    extraction_status: Mapped[str] = mapped_column(String(20), server_default="NOT_REQUESTED")
    # Precisión del campo context del gráfico: cuatro valores opcionales independientes.
    context_origin: Mapped[str | None] = mapped_column(Text)
    context_author: Mapped[str | None] = mapped_column(Text)
    context_channel: Mapped[str | None] = mapped_column(Text)
    context_reason: Mapped[str | None] = mapped_column(Text)


class Analysis(Identity, Base):
    __tablename__ = "analyses"
    __table_args__ = (
        CheckConstraint(
            "normalization_status IS NULL OR normalization_status IN ('VALID','INVALID','ERROR')",
            name="normalization_domain",
        ),
        CheckConstraint(
            "normalization_status IS DISTINCT FROM 'VALID' OR (normalization_schema_version IS NOT NULL AND normalization_source_sha256 IS NOT NULL AND normalization_checked_at IS NOT NULL AND priority_level IS NOT NULL AND priority_score IS NOT NULL AND explanation IS NOT NULL AND model_name IS NOT NULL AND prompt_version IS NOT NULL)",
            name="normalization_valid_fields",
        ),
        CheckConstraint(
            "inference_status IS NULL OR inference_status IN ('RUNNING','RESPONSE_RECEIVED','FAILED')",
            name="inference_domain",
        ),
        CheckConstraint("formal_code ~ '^AN-[0-9]{12}$'", name="formal_code_domain"),
        CheckConstraint("length(btrim(code)) > 0", name="code_not_empty"),
        CheckConstraint(
            "request_status IN ('RECEIVED','NORMALIZING','REQUESTED','VALIDATED','PERSISTED','PENDING','FAILED')",
            name="request_domain",
        ),
        CheckConstraint(
            "review_status IN ('NEW','IN_REVIEW','OBSERVED','REVIEWED')", name="review_domain"
        ),
        CheckConstraint(
            "priority_level IS NULL OR priority_level IN ('LOW','MEDIUM','HIGH')",
            name="priority_domain",
        ),
        CheckConstraint(
            "priority_score IS NULL OR priority_score BETWEEN 0 AND 100", name="score_range"
        ),
        CheckConstraint(
            "request_status NOT IN ('VALIDATED','PERSISTED') OR "
            "(priority_level IS NOT NULL AND priority_score IS NOT NULL AND explanation IS NOT NULL "
            "AND model_name IS NOT NULL AND prompt_version IS NOT NULL)",
            name="validated_result_fields",
        ),
        CheckConstraint("attempt_count >= 0", name="nonnegative_attempts"),
    )
    # Preserve the legacy technical code; formal identity is independent and DB-generated.
    code: Mapped[str] = mapped_column(String(64), unique=True)
    formal_code: Mapped[str] = mapped_column(
        String(15),
        unique=True,
        server_default=text(
            "'AN-' || lpad(nextval('analysis_formal_number_seq'::regclass)::text, 12, '0')"
        ),
    )
    idempotency_key: Mapped[UUID] = mapped_column(unique=True)
    content_id: Mapped[UUID] = mapped_column(
        ForeignKey("contents.id", ondelete="RESTRICT"), index=True
    )
    requested_by: Mapped[UUID] = mapped_column(
        ForeignKey("users.id", ondelete="RESTRICT"), index=True
    )
    assigned_to: Mapped[UUID | None] = mapped_column(
        ForeignKey("users.id", ondelete="RESTRICT"), index=True
    )
    request_status: Mapped[str] = mapped_column(String(20), server_default="RECEIVED")
    review_status: Mapped[str] = mapped_column(String(20), server_default="NEW")
    priority_level: Mapped[str | None] = mapped_column(String(10))
    priority_score: Mapped[int | None] = mapped_column(Integer)
    explanation: Mapped[str | None] = mapped_column(Text)
    model_name: Mapped[str | None] = mapped_column(String(120))
    prompt_version: Mapped[str | None] = mapped_column(String(64))
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    attempt_count: Mapped[int] = mapped_column(Integer, server_default="0")
    last_error_code: Mapped[str | None] = mapped_column(String(64))
    inference_status: Mapped[str | None] = mapped_column(String(24), index=True)
    provider_name: Mapped[str | None] = mapped_column(String(40))
    deployment_name: Mapped[str | None] = mapped_column(String(120))
    prompt_sha256: Mapped[str | None] = mapped_column(String(64))
    input_sha256: Mapped[str | None] = mapped_column(String(64))
    provider_response: Mapped[dict | None] = mapped_column(JSONB)
    provider_metadata: Mapped[dict | None] = mapped_column(JSONB)
    provider_responded_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    execution_deadline: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    normalization_status: Mapped[str | None] = mapped_column(String(16))
    normalization_schema_version: Mapped[str | None] = mapped_column(String(64))
    normalization_source_sha256: Mapped[str | None] = mapped_column(String(64))
    normalization_error_code: Mapped[str | None] = mapped_column(String(64))
    normalization_checked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class RiskIndicator(Identity, Base):
    __tablename__ = "risk_indicators"
    __table_args__ = (
        UniqueConstraint(
            "analysis_id",
            "normalization_position",
            name="uq_risk_indicators_normalization_position",
        ),
        CheckConstraint(
            "normalization_position IS NULL OR normalization_position BETWEEN 0 AND 19",
            name="normalization_position_range",
        ),
        CheckConstraint("severity IN ('LOW','MEDIUM','HIGH')", name="severity_domain"),
        CheckConstraint("length(btrim(indicator_type)) > 0", name="type_not_empty"),
        CheckConstraint("length(btrim(evidence_text)) > 0", name="evidence_not_empty"),
    )
    analysis_id: Mapped[UUID] = mapped_column(
        ForeignKey("analyses.id", ondelete="RESTRICT"), index=True
    )
    indicator_type: Mapped[str] = mapped_column(String(100))
    severity: Mapped[str] = mapped_column(String(10))
    evidence_text: Mapped[str] = mapped_column(Text)
    normalization_position: Mapped[int | None] = mapped_column(Integer)


class AnalysisAssignment(Identity, Base):
    __tablename__ = "analysis_assignments"
    __table_args__ = (
        CheckConstraint("ended_at IS NULL OR ended_at >= assigned_at", name="date_order"),
        Index(
            "uq_analysis_assignments_current",
            "analysis_id",
            unique=True,
            postgresql_where=text("ended_at IS NULL"),
        ),
    )
    analysis_id: Mapped[UUID] = mapped_column(
        ForeignKey("analyses.id", ondelete="RESTRICT"), index=True
    )
    assigned_by: Mapped[UUID] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"))
    assigned_to: Mapped[UUID] = mapped_column(
        ForeignKey("users.id", ondelete="RESTRICT"), index=True
    )
    assigned_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    ended_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class Feedback(Identity, Base):
    __tablename__ = "feedbacks"
    __table_args__ = (
        UniqueConstraint("analysis_id", "version_no"),
        CheckConstraint("version_no > 0", name="positive_version"),
        CheckConstraint(
            "decision IN ('CONFIRM','ADJUST','DISCARD','COMMENT')", name="decision_domain"
        ),
        CheckConstraint(
            "corrected_priority IS NULL OR corrected_priority IN ('LOW','MEDIUM','HIGH')",
            name="priority_domain",
        ),
        CheckConstraint(
            "decision <> 'ADJUST' OR (corrected_priority IS NOT NULL AND comment IS NOT NULL "
            "AND length(btrim(comment)) > 0)",
            name="adjustment_fields",
        ),
        CheckConstraint(
            "explanation_assessment IS NULL OR explanation_assessment IN ('ADEQUATE','CORRECTION')",
            name="assessment_domain",
        ),
        CheckConstraint(
            "explanation_assessment IS DISTINCT FROM 'CORRECTION' OR "
            "(explanation_correction IS NOT NULL AND length(btrim(explanation_correction)) > 0)",
            name="correction_required",
        ),
    )
    analysis_id: Mapped[UUID] = mapped_column(
        ForeignKey("analyses.id", ondelete="RESTRICT"), index=True
    )
    author_id: Mapped[UUID] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"))
    version_no: Mapped[int] = mapped_column(Integer)
    decision: Mapped[str] = mapped_column(String(12))
    corrected_priority: Mapped[str | None] = mapped_column(String(10))
    explanation_assessment: Mapped[str | None] = mapped_column(String(12))
    explanation_correction: Mapped[str | None] = mapped_column(Text)
    comment: Mapped[str | None] = mapped_column(Text)


class FeedbackResponse(Identity, Base):
    __tablename__ = "feedback_responses"
    __table_args__ = (CheckConstraint("length(btrim(response)) > 0", name="response_not_empty"),)
    feedback_id: Mapped[UUID] = mapped_column(
        ForeignKey("feedbacks.id", ondelete="RESTRICT"), index=True
    )
    responder_id: Mapped[UUID] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"))
    response: Mapped[str] = mapped_column(Text)


class AnalysisDecision(Identity, Base):
    __tablename__ = "analysis_decisions"
    __table_args__ = (
        UniqueConstraint("idempotency_key"),
        CheckConstraint("decision IN ('CONFIRM','ADJUST','DISCARD')", name="decision_domain"),
        CheckConstraint("corrected_priority IS NULL OR corrected_priority IN ('LOW','MEDIUM','HIGH')", name="priority_domain"),
        CheckConstraint("decision <> 'ADJUST' OR (corrected_priority IS NOT NULL AND length(btrim(justification)) > 0)", name="adjustment_required"),
    )
    analysis_id: Mapped[UUID] = mapped_column(ForeignKey("analyses.id", ondelete="RESTRICT"), index=True)
    author_id: Mapped[UUID] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"), index=True)
    idempotency_key: Mapped[UUID] = mapped_column(unique=True)
    decision: Mapped[str] = mapped_column(String(8))
    corrected_priority: Mapped[str | None] = mapped_column(String(10))
    justification: Mapped[str | None] = mapped_column(Text)


class ExplanationReview(Identity, Base):
    __tablename__ = "explanation_reviews"
    __table_args__ = (
        UniqueConstraint("idempotency_key"),
        CheckConstraint("assessment IN ('ADEQUATE','CORRECTION')", name="assessment_domain"),
        CheckConstraint("assessment <> 'CORRECTION' OR length(btrim(revised_explanation)) > 0", name="revision_required"),
    )
    analysis_id: Mapped[UUID] = mapped_column(ForeignKey("analyses.id", ondelete="RESTRICT"), index=True)
    author_id: Mapped[UUID] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"), index=True)
    idempotency_key: Mapped[UUID] = mapped_column(unique=True)
    assessment: Mapped[str] = mapped_column(String(10))
    revised_explanation: Mapped[str | None] = mapped_column(Text)


class AuditLog(Identity, Base):
    __tablename__ = "audit_logs"
    __table_args__ = (
        CheckConstraint("length(btrim(action)) > 0", name="action_not_empty"),
        CheckConstraint("jsonb_typeof(details) = 'object'", name="details_object"),
    )
    user_id: Mapped[UUID | None] = mapped_column(
        ForeignKey("users.id", ondelete="RESTRICT"), index=True
    )
    entity_type: Mapped[str] = mapped_column(String(64))
    # Referencia polimórfica; las FK concretas se aplican a las tablas operativas.
    entity_id: Mapped[UUID | None]
    action: Mapped[str] = mapped_column(String(100))
    details: Mapped[dict] = mapped_column(JSONB, server_default=text("'{}'::jsonb"))
