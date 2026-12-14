"""Register global exception handlers."""

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from releaseguard.infrastructure.errors import (
    ReleaseGuardError,
    SpecNotFoundError,
    SpecValidationError,
)
from releaseguard.infrastructure.jira.errors import (
    JiraAuthError,
    JiraNotConfiguredError,
    JiraRateLimitError,
)
from releaseguard.infrastructure.logging import get_logger

logger = get_logger(__name__)


def register_exception_handlers(app: FastAPI) -> None:
    @app.exception_handler(SpecNotFoundError)
    async def spec_not_found(_: Request, exc: SpecNotFoundError) -> JSONResponse:
        return JSONResponse(status_code=404, content={"error": "spec_not_found", "detail": str(exc)})

    @app.exception_handler(SpecValidationError)
    async def spec_validation(_: Request, exc: SpecValidationError) -> JSONResponse:
        return JSONResponse(status_code=422, content={"error": "spec_validation", "detail": str(exc)})

    @app.exception_handler(JiraNotConfiguredError)
    async def jira_not_configured(_: Request, exc: JiraNotConfiguredError) -> JSONResponse:
        return JSONResponse(status_code=503, content={"error": "jira_not_configured", "detail": str(exc)})

    @app.exception_handler(JiraAuthError)
    async def jira_auth(_: Request, exc: JiraAuthError) -> JSONResponse:
        return JSONResponse(status_code=502, content={"error": "jira_auth", "detail": str(exc)})

    @app.exception_handler(JiraRateLimitError)
    async def jira_rate_limit(_: Request, exc: JiraRateLimitError) -> JSONResponse:
        return JSONResponse(status_code=429, content={"error": "jira_rate_limit", "detail": str(exc)})

    @app.exception_handler(ReleaseGuardError)
    async def release_guard(_: Request, exc: ReleaseGuardError) -> JSONResponse:
        logger.warning("release_guard_error", detail=str(exc))
        return JSONResponse(status_code=400, content={"error": "release_guard", "detail": str(exc)})

    @app.exception_handler(Exception)
    async def unhandled(_: Request, exc: Exception) -> JSONResponse:
        logger.exception("unhandled_error")
        return JSONResponse(
            status_code=500,
            content={"error": "internal_error", "detail": "An unexpected error occurred"},
        )