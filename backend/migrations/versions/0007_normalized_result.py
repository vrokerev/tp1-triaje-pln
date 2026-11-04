"""HU-13 additive validation metadata and immutable normalized output."""

import sqlalchemy as sa
from alembic import op

revision = "0007_normalized_result"
down_revision = "0006_inference_transport"
branch_labels = None
depends_on = None


def upgrade():
    for name, kind in [
        ("normalization_status", sa.String(16)),
        ("normalization_schema_version", sa.String(64)),
        ("normalization_source_sha256", sa.String(64)),
        ("normalization_error_code", sa.String(64)),
        ("normalization_checked_at", sa.DateTime(timezone=True)),
    ]:
        op.add_column("analyses", sa.Column(name, kind, nullable=True))
    op.create_check_constraint(
        op.f("ck_analyses_normalization_domain"),
        "analyses",
        "normalization_status IS NULL OR normalization_status IN ('VALID','INVALID','ERROR')",
    )
    op.create_check_constraint(
        op.f("ck_analyses_normalization_valid_fields"),
        "analyses",
        "normalization_status IS DISTINCT FROM 'VALID' OR (normalization_schema_version IS NOT NULL AND normalization_source_sha256 IS NOT NULL AND normalization_checked_at IS NOT NULL AND priority_level IS NOT NULL AND priority_score IS NOT NULL AND explanation IS NOT NULL AND model_name IS NOT NULL AND prompt_version IS NOT NULL)",
    )
    op.execute("""CREATE FUNCTION protect_normalized_result() RETURNS trigger LANGUAGE plpgsql AS $$
    BEGIN
      IF OLD.normalization_status='VALID' AND (
        ROW(NEW.priority_level,NEW.priority_score,NEW.explanation,NEW.model_name,NEW.prompt_version,
            NEW.normalization_status,NEW.normalization_schema_version,NEW.normalization_source_sha256,
            NEW.normalization_error_code,NEW.normalization_checked_at,NEW.provider_response,NEW.provider_metadata,
            NEW.provider_responded_at,NEW.completed_at)
        IS DISTINCT FROM
        ROW(OLD.priority_level,OLD.priority_score,OLD.explanation,OLD.model_name,OLD.prompt_version,
            OLD.normalization_status,OLD.normalization_schema_version,OLD.normalization_source_sha256,
            OLD.normalization_error_code,OLD.normalization_checked_at,OLD.provider_response,OLD.provider_metadata,
            OLD.provider_responded_at,OLD.completed_at)) THEN
          RAISE EXCEPTION 'Normalized output is immutable' USING ERRCODE='23514';
      END IF;
      RETURN NEW;
    END $$""")
    op.execute(
        "CREATE TRIGGER normalized_result_immutable BEFORE UPDATE ON analyses FOR EACH ROW EXECUTE FUNCTION protect_normalized_result()"
    )
    op.execute("""CREATE FUNCTION protect_normalized_indicator() RETURNS trigger LANGUAGE plpgsql AS $$
    DECLARE old_case uuid; new_case uuid;
    BEGIN
      IF TG_OP <> 'INSERT' THEN old_case=OLD.analysis_id; END IF;
      IF TG_OP <> 'DELETE' THEN new_case=NEW.analysis_id; END IF;
      IF EXISTS(SELECT 1 FROM analyses WHERE id IN (old_case,new_case) AND normalization_status='VALID') THEN
        RAISE EXCEPTION 'Normalized indicators are immutable' USING ERRCODE='23514';
      END IF;
      IF TG_OP='DELETE' THEN RETURN OLD; ELSE RETURN NEW; END IF;
    END $$""")
    op.execute(
        "CREATE TRIGGER normalized_indicators_immutable BEFORE INSERT OR UPDATE OR DELETE ON risk_indicators FOR EACH ROW EXECUTE FUNCTION protect_normalized_indicator()"
    )


def downgrade():
    raise RuntimeError(
        "La normalización persistida requiere un plan autorizado de conservación para revertirse."
    )
