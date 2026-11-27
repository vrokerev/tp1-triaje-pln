"""HU-09 integrity hash and extraction message; original values untouched."""

import sqlalchemy as sa
from alembic import op

revision = "0004_file_metadata"
down_revision = "0003_url_origin"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column("contents", sa.Column("file_sha256", sa.String(64), nullable=True))
    op.add_column("contents", sa.Column("extraction_message", sa.String(240), nullable=True))
    op.create_check_constraint(
        op.f("ck_contents_file_hash_domain"),
        "contents",
        "file_sha256 IS NULL OR file_sha256 ~ '^[0-9a-f]{64}$'",
    )


def downgrade():
    op.drop_constraint(op.f("ck_contents_file_hash_domain"), "contents", type_="check")
    op.drop_column("contents", "extraction_message")
    op.drop_column("contents", "file_sha256")
