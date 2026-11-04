"""Test-only factory: cannot run in development/production or a main database schema."""

import os
import re

from app.core.config import load_settings
from app.inference.provider import FoundryAdapter
from app.main import create_app as production_app
from sqlalchemy.engine import make_url

from scripts.hu12_fixture import LoopbackTransport


class ControlledAdapter(FoundryAdapter):
    mode = "CONTROLLED_PROVIDER_TEST"


def create_app():
    s = load_settings()
    schema_option = make_url(s.database_url.get_secret_value()).query.get("options", "")
    if s.environment != "test" or not re.fullmatch(
        r"-csearch_path=tp1_(?:test_e2e|demo_hu12)_[a-f0-9]{32}", schema_option
    ):
        raise RuntimeError(
            "El proveedor controlado requiere esquema aislado y ENVIRONMENT=test"
        )
    app = production_app(s)
    # Only fake credentials, read from the isolated runner environment; never main .env edits.
    app.state.inference_provider = ControlledAdapter(
        s, transport=lambda: LoopbackTransport(int(os.environ["HU12_PROVIDER_PORT"]))
    )
    return app
