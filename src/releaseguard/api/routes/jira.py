"""Read-only Jira issue search endpoints."""

from fastapi import APIRouter, Depends, HTTPException

from releaseguard.api.dependencies import get_fetch_jira_issues_use_case
from releaseguard.api.mappers import to_jira_search_response
from releaseguard.application.models import JiraSearchIssuesRequest, JiraSearchIssuesResponse
from releaseguard.application.use_cases import FetchReleaseTicketsByJql
from releaseguard.infrastructure.jira.errors import (
    JiraAuthError,
    JiraError,
    JiraNotConfiguredError,
    JiraRateLimitError,
)
from releaseguard.infrastructure.logging import get_logger

logger = get_logger(__name__)

router = APIRouter(prefix="/jira", tags=["jira"])


@router.post("/issues/search", response_model=JiraSearchIssuesResponse)
def search_jira_issues(
    body: JiraSearchIssuesRequest,
    use_case: FetchReleaseTicketsByJql = Depends(get_fetch_jira_issues_use_case),
) -> JiraSearchIssuesResponse:
    try:
        logger.info("api_jira_search", jql=body.jql, max_issues=body.max_issues)
        tickets = use_case.execute(body.jql, max_issues=body.max_issues)
        return to_jira_search_response(tickets)
    except JiraNotConfiguredError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except JiraAuthError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc
    except JiraRateLimitError as exc:
        raise HTTPException(status_code=429, detail=str(exc)) from exc
    except JiraError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc