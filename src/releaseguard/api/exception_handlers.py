"""Register global exception handlers."""

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from releaseguard.infrastructure.errors import ReleaseGuardError, SpecNotFoundError, SpecValidationError
from releaseguard.infrastructure.logging import get_logger

logger = get_logger(__name__)


def register_exception_handlers(app: FastAPI) -> None:
    @app.exception_handler(SpecNotFoundError)
    async def spec_not_found(_: Request, exc: SpecNotFoundError) -> JSONResponse:
        return JSONResponse(status_code=404, content={"error": "spec_not_found", "detail": str(exc)})

    @app.exception_handler(SpecValidationError)
    async def spec_validation(_: Request, exc: SpecValidationError) -> JSONResponse:
        return JSONResponse(status_code=422, content={"error": "spec_validation", "detail": str(exc)})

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