from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from app.admin.router import router as admin_router
from app.auth.router import LoginLimiter, router
from app.contents.collection_router import router as collection_router
from app.contents.extraction import LinkExtractor
from app.contents.file_router import router as file_router
from app.contents.identity_router import router as identity_router
from app.contents.limits import TextBodyLimitMiddleware
from app.contents.receipts import ExtractionReceipts
from app.contents.router import router as content_router
from app.contents.storage import ObjectStore
from app.core.config import Settings, load_settings
from app.database import build_engine
from app.feedback_router import router as feedback_router
from app.history_router import router as history_router
from app.inference.provider import FoundryAdapter
from app.inference.router import router as inference_router
from app.review_router import router as review_router
from app.supervision_analysis_router import router as supervision_analysis_router


def create_app(settings: Settings | None = None) -> FastAPI:
    config = settings if settings is not None else load_settings()
    engine = build_engine(config)

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        yield
        engine.dispose()

    app = FastAPI(title="TP1 · Base técnica", version="0.1.0", lifespan=lifespan)
    app.state.engine = engine
    app.state.inference_provider = FoundryAdapter(config)
    app.state.settings = config
    app.state.object_store = ObjectStore(config)
    app.state.link_extractor = LinkExtractor()
    app.state.extraction_receipts = ExtractionReceipts(
        config.link_receipt_secret.get_secret_value().encode()
        if config.link_receipt_secret
        else None
    )
    app.state.login_limiter = LoginLimiter()
    app.add_middleware(TextBodyLimitMiddleware, file_max_bytes=config.file_max_bytes)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=config.cors_origins,
        allow_methods=["GET", "POST", "PATCH"],
        allow_headers=["Content-Type"],
        allow_credentials=True,
    )

    @app.get("/health")
    def health():
        return {"status": "ok", "service": "tp1-api", "version": "0.1.0"}

    @app.get("/health/ready")
    def ready():
        try:
            with engine.connect() as connection:
                connection.execute(text("SELECT 1"))
                revision = connection.execute(
                    text("SELECT version_num FROM alembic_version")
                ).scalar_one()
            if revision != "0009_hu22_hu23_reviews":
                return JSONResponse(status_code=503, content={"status": "not_ready"})
        except SQLAlchemyError:
            return JSONResponse(status_code=503, content={"status": "not_ready"})
        return {"status": "ready", "database": "connected", "schema": "current"}

    @app.exception_handler(RequestValidationError)
    async def validation_error(request: Request, error: RequestValidationError):
        # FastAPI no debe devolver el input recibido (puede contener contraseñas).
        return JSONResponse(
            status_code=422, content={"detail": "Revise los campos obligatorios y su formato"}
        )

    @app.middleware("http")
    async def private_responses(request: Request, call_next):
        response = await call_next(request)
        if request.url.path.startswith("/api/v1/"):
            response.headers["Cache-Control"] = "no-store"
            response.headers["Pragma"] = "no-cache"
        return response

    app.include_router(router)
    app.include_router(admin_router)
    app.include_router(file_router)
    app.include_router(content_router)
    app.include_router(identity_router)
    app.include_router(collection_router)
    app.include_router(inference_router)
    app.include_router(feedback_router)
    app.include_router(history_router)
    app.include_router(supervision_analysis_router)
    app.include_router(review_router)
    return app
