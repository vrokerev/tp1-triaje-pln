from alembic import context

from app import models  # noqa: F401
from app.auth import models as auth_models  # noqa: F401
from app.core.config import load_settings
from app.database import Base, build_engine

target_metadata = Base.metadata


def configure(connection):
    context.configure(connection=connection, target_metadata=target_metadata, compare_type=True)
    with context.begin_transaction():
        context.run_migrations()


if context.is_offline_mode():
    # Evitar imprimir URLs privadas en salidas offline.
    context.configure(
        dialect_name="postgresql", target_metadata=target_metadata, literal_binds=True
    )
    with context.begin_transaction():
        context.run_migrations()
else:
    connection = context.config.attributes.get("connection")
    if connection is not None:
        configure(connection)
    else:
        engine = build_engine(load_settings())
        try:
            with engine.connect() as connection:
                configure(connection)
        finally:
            engine.dispose()
