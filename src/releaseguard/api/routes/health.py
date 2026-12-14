"""Health and metadata endpoints."""

from fastapi import APIRouter, Depends

from releaseguard import __version__
from releaseguard.api.dependencies import get_settings
from releaseguard.infrastructure.config import Settings

router = APIRouter(tags=["health"])


@router.get("/health")
def health(settings: Settings = Depends(get_settings)) -> dict:
    return {
        "status": "ok",
        "service": "releaseguard-ai",
        "version": __version__,
        "environment": settings.environment,
    }