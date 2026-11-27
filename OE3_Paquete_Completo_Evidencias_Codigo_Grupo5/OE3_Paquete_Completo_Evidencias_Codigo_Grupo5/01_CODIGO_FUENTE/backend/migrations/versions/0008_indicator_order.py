"""Preserve provider indicator order without duplicating normalized documents."""

import sqlalchemy as sa
from alembic import op

revision = "0008_indicator_order"
down_revision = "0007_normalized_result"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column(
        "risk_indicators", sa.Column("normalization_position", sa.Integer(), nullable=True)
    )
    op.create_unique_constraint(
        op.f("uq_risk_indicators_normalization_position"),
        "risk_indicators",
        ["analysis_id", "normalization_position"],
    )
    op.create_check_constraint(
        op.f("ck_risk_indicators_normalization_position_range"),
        "risk_indicators",
        "normalization_position IS NULL OR normalization_position BETWEEN 0 AND 19",
    )


def downgrade():
    raise RuntimeError(
        "El orden persistido de indicadores requiere un plan de conservación para revertirse."
    )
