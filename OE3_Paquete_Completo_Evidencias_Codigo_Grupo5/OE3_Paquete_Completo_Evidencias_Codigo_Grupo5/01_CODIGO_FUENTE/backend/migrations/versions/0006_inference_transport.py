"""HU-12 additive technical transport metadata; no historical row updates."""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "0006_inference_transport"
down_revision = "0005_analysis_identity"
branch_labels = None
depends_on = None


def upgrade():
    for name, kind in [
        ("inference_status", sa.String(24)),
        ("provider_name", sa.String(40)),
        ("deployment_name", sa.String(120)),
        ("prompt_sha256", sa.String(64)),
        ("input_sha256", sa.String(64)),
        ("provider_response", postgresql.JSONB()),
        ("provider_metadata", postgresql.JSONB()),
        ("provider_responded_at", sa.DateTime(timezone=True)),
        ("execution_deadline", sa.DateTime(timezone=True)),
    ]:
        op.add_column("analyses", sa.Column(name, kind, nullable=True))
    op.create_check_constraint(
        op.f("ck_analyses_inference_domain"),
        "analyses",
        "inference_status IS NULL OR inference_status IN ('RUNNING','RESPONSE_RECEIVED','FAILED')",
    )
    op.create_index("ix_analyses_inference_status", "analyses", ["inference_status"])


def downgrade():
    raise RuntimeError(
        "Los metadatos y respuestas técnicas requieren un plan autorizado de conservación."
    )
