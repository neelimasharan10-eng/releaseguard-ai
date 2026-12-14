"""Release readiness endpoints."""

from fastapi import APIRouter, Depends, HTTPException

from releaseguard.api.dependencies import get_evaluate_use_case, get_orchestrate_use_case
from releaseguard.api.mappers import to_consolidated_response, to_readiness_response
from releaseguard.application.models import (
    ConsolidatedReleaseReportResponse,
    EvaluateReleaseRequest,
    OrchestrateReleaseRequest,
    ReadinessReportResponse,
)
from releaseguard.application.use_cases import EvaluateReleaseReadiness, OrchestrateReleaseReadiness
from releaseguard.infrastructure.jira.errors import JiraNotConfiguredError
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


@router.post("/orchestrate", response_model=ConsolidatedReleaseReportResponse)
async def orchestrate_release(
    body: OrchestrateReleaseRequest,
    use_case: OrchestrateReleaseReadiness = Depends(get_orchestrate_use_case),
) -> ConsolidatedReleaseReportResponse:
    try:
        if body.inline_spec is not None:
            report = await use_case.from_spec(
                body.inline_spec,
                jql=body.jql,
                max_jira_issues=body.max_jira_issues,
            )
        elif body.spec_path:
            logger.info("orchestrate_release", spec_path=body.spec_path, jql=body.jql)
            report = await use_case.from_path(
                body.spec_path,
                jql=body.jql,
                max_jira_issues=body.max_jira_issues,
            )
        else:
            raise HTTPException(
                status_code=422,
                detail="Provide spec_path or inline_spec",
            )
    except JiraNotConfiguredError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    return to_consolidated_response(report)