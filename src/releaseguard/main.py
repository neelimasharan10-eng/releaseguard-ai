"""FastAPI application entrypoint."""

from contextlib import asynccontextmanager

from fastapi import FastAPI

from releaseguard.api.dependencies import get_settings
from releaseguard.api.exception_handlers import register_exception_handlers
from releaseguard.api.routes import health, jira, releases
from releaseguard.infrastructure.logging import configure_logging


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = get_settings()
    configure_logging(settings.log_level, settings.environment)
    yield


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(
        title="ReleaseGuard AI",
        description="AI-powered QA release readiness",
        version=__import__("releaseguard").__version__,
        lifespan=lifespan,
        docs_url="/docs" if settings.environment != "production" else None,
    )
    register_exception_handlers(app)
    app.include_router(health.router)
    app.include_router(releases.router, prefix="/api/v1")
    app.include_router(jira.router, prefix="/api/v1")
    return app


app = create_app()