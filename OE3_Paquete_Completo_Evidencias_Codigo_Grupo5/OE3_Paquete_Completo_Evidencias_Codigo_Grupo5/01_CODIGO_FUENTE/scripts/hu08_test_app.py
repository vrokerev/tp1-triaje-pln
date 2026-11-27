"""Explicit isolated test factory. Cannot target the real application database schema."""

import os
import re
import ssl

from app.contents.extraction import LinkExtractor
from app.core.config import load_settings
from app.main import create_app as production_app
from sqlalchemy.engine import make_url

from scripts.hu08_fixture import fixture_connector, fixture_resolver


def create_app():
    settings = load_settings()
    options = make_url(settings.database_url.get_secret_value()).query.get(
        "options", ""
    )
    if settings.environment != "test" or not re.fullmatch(
        r"-csearch_path=tp1_(?:test_e2e|demo_hu08)_[a-f0-9]{32}", options
    ):
        raise RuntimeError(
            "El adaptador requiere un esquema aislado de prueba o demostración"
        )
    app = production_app(settings)
    app.state.link_extractor = LinkExtractor(
        resolver=fixture_resolver,
        connector=fixture_connector(
            int(os.environ["HU08_HTTP_PORT"]), int(os.environ["HU08_HTTPS_PORT"])
        ),
        tls_context=ssl.create_default_context(cafile=os.environ["HU08_CA_FILE"]),
    )
    return app
