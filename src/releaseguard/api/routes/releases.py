"""Release readiness endpoints."""

from fastapi import APIRouter, Depends, HTTPException

from releaseguard.api.dependencies import get_evaluate_use_case
from releaseguard.api.mappers import to_readiness_response
from releaseguard.application.models import EvaluateReleaseRequest, ReadinessReportResponse
from releaseguard.application.use_cases import EvaluateReleaseReadiness
from releaseguard.infrastructure.logging import get_logger

logger = get_logger(__name__)

router = APIRouter(prefix="/releases", tags=["releases"])


@router.post("/evaluate", response_model=ReadinessReportResponse)
def evaluate_release(
    body: EvaluateReleaseRequest,
    use_case: EvaluateReleaseReadiness = Depends(get_evaluate_use_case),
) -> ReadinessReportResponse:
    if body.inline_spec is not None:
        report = use_case.from_spec(body.inline_spec)
    elif body.spec_path:
        logger.info("evaluate_release", spec_path=body.spec_path)
        report = use_case.from_path(body.spec_path)
    else:
        raise HTTPException(
            status_code=422,
            detail="Provide spec_path or inline_spec",
        )
    return to_readiness_response(report)