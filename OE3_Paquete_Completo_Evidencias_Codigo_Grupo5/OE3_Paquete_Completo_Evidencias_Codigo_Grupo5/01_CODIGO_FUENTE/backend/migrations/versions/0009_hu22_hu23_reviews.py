"""HU-22/HU-23 independent human review histories."""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "0009_hu22_hu23_reviews"
down_revision = "0008_indicator_order"
branch_labels = None
depends_on = None

def upgrade():
    for table, assessment in (("analysis_decisions", False), ("explanation_reviews", True)):
        columns = [
            sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
            sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
            sa.Column("analysis_id", postgresql.UUID(as_uuid=True), nullable=False),
            sa.Column("author_id", postgresql.UUID(as_uuid=True), nullable=False),
            sa.Column("idempotency_key", postgresql.UUID(as_uuid=True), nullable=False),
        ]
        if assessment:
            columns += [sa.Column("assessment", sa.String(10), nullable=False), sa.Column("revised_explanation", sa.Text())]
        else:
            columns += [sa.Column("decision", sa.String(8), nullable=False), sa.Column("corrected_priority", sa.String(10)), sa.Column("justification", sa.Text())]
        constraints = [sa.ForeignKeyConstraint(["analysis_id"], ["analyses.id"], ondelete="RESTRICT"), sa.ForeignKeyConstraint(["author_id"], ["users.id"], ondelete="RESTRICT"), sa.UniqueConstraint("idempotency_key")]
        if assessment:
            constraints += [sa.CheckConstraint("assessment IN ('ADEQUATE','CORRECTION')", name="assessment_domain"), sa.CheckConstraint("assessment <> 'CORRECTION' OR length(btrim(revised_explanation)) > 0", name="revision_required")]
        else:
            constraints += [sa.CheckConstraint("decision IN ('CONFIRM','ADJUST','DISCARD')", name="decision_domain"), sa.CheckConstraint("corrected_priority IS NULL OR corrected_priority IN ('LOW','MEDIUM','HIGH')", name="priority_domain"), sa.CheckConstraint("decision <> 'ADJUST' OR (corrected_priority IS NOT NULL AND length(btrim(justification)) > 0)", name="adjustment_required")]
        op.create_table(table, *columns, *constraints)
        op.create_index(op.f("ix_%s_analysis_id" % table), table, ["analysis_id"])

def downgrade():
    op.drop_table("explanation_reviews")
    op.drop_table("analysis_decisions")
