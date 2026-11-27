"""HU-11 additive formal identity. Original code/UUID/timestamps/relations stay intact."""

import sqlalchemy as sa
from alembic import op

revision = "0005_analysis_identity"
down_revision = "0004_file_metadata"
branch_labels = None
depends_on = None


def upgrade():
    op.execute(
        "CREATE SEQUENCE analysis_formal_number_seq AS bigint MINVALUE 1 MAXVALUE 999999999999 START 1 NO CYCLE CACHE 1"
    )
    op.add_column("analyses", sa.Column("formal_code", sa.String(15), nullable=True))
    op.execute("""DO $$ BEGIN
        IF (SELECT count(*) FROM analyses) > 999999999999 THEN
            RAISE EXCEPTION 'Formal identity capacity exceeded';
        END IF;
    END $$""")
    # Stable total ordering for historical rows, including equal timestamps.
    op.execute("""WITH numbered AS (
        SELECT id, row_number() OVER (ORDER BY created_at, id) AS n FROM analyses
    ) UPDATE analyses a SET formal_code = 'AN-' || lpad(numbered.n::text, 12, '0')
      FROM numbered WHERE a.id = numbered.id""")
    op.execute("""SELECT setval('analysis_formal_number_seq'::regclass,
        GREATEST((SELECT count(*) FROM analyses), 1),
        (SELECT count(*) > 0 FROM analyses))""")
    op.alter_column(
        "analyses",
        "formal_code",
        nullable=False,
        server_default=sa.text(
            "'AN-' || lpad(nextval('analysis_formal_number_seq'::regclass)::text, 12, '0')"
        ),
    )
    op.create_unique_constraint(op.f("uq_analyses_formal_code"), "analyses", ["formal_code"])
    op.create_check_constraint(
        op.f("ck_analyses_formal_code_domain"), "analyses", "formal_code ~ '^AN-[0-9]{12}$'"
    )
    op.execute("ALTER SEQUENCE analysis_formal_number_seq OWNED BY analyses.formal_code")
    op.execute("""CREATE FUNCTION protect_analysis_identity() RETURNS trigger LANGUAGE plpgsql AS $$
    BEGIN
        IF NEW.formal_code IS DISTINCT FROM OLD.formal_code OR NEW.created_at IS DISTINCT FROM OLD.created_at THEN
            RAISE EXCEPTION 'Analysis identity and creation timestamp are immutable' USING ERRCODE = '23514';
        END IF;
        RETURN NEW;
    END $$""")
    op.execute("""CREATE TRIGGER analyses_identity_immutable BEFORE UPDATE ON analyses
                  FOR EACH ROW EXECUTE FUNCTION protect_analysis_identity()""")


def downgrade():
    raise RuntimeError(
        "La identidad formal persistida no se elimina automáticamente. Requiere un plan explícito de conservación."
    )
