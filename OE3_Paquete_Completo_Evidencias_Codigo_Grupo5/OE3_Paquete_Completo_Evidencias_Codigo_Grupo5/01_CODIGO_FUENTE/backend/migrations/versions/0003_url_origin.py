"""HU-08: procedencia del texto. Sin reescribir registros preexistentes."""

import sqlalchemy as sa
from alembic import op

revision = "0003_url_origin"
down_revision = "0002_auth_sessions"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column("contents", sa.Column("text_origin", sa.String(16), nullable=True))
    op.create_check_constraint(
        op.f("ck_contents_text_origin_domain"),
        "contents",
        "text_origin IS NULL OR text_origin IN ('MANUAL','AUTOMATIC')",
    )


def downgrade():
    op.drop_constraint(op.f("ck_contents_text_origin_domain"), "contents", type_="check")
    op.drop_column("contents", "text_origin")
