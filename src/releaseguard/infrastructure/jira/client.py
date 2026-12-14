"""Read-only Jira Cloud client."""

from __future__ import annotations

import httpx

from releaseguard.domain.ports import JiraIssueReader
from releaseguard.infrastructure.config import Settings
from releaseguard.infrastructure.jira.errors import JiraNotConfiguredError
from releaseguard.infrastructure.jira.http import JiraHttpClient
from releaseguard.infrastructure.jira.models import (
    JiraChangelogEntry,
    JiraComment,
    JiraReleaseTicket,
    map_issue_fields,
)
from releaseguard.infrastructure.jira.pagination import (
    DEFAULT_PAGE_SIZE,
    paginate_search_issues,
    paginate_start_at,
)
from releaseguard.infrastructure.logging import get_logger

logger = get_logger(__name__)

_BASE_FIELDS = [
    "summary",
    "description",
    "status",
    "priority",
    "assignee",
    "issuelinks",
    "attachment",
]


class JiraReadOnlyClient(JiraIssueReader):
    def __init__(self, settings: Settings, http: JiraHttpClient | None = None) -> None:
        if not settings.jira_configured:
            raise JiraNotConfiguredError(
                "Jira is not configured. Set RELEASEGUARD_JIRA_BASE_URL, "
                "RELEASEGUARD_JIRA_EMAIL, and RELEASEGUARD_JIRA_API_TOKEN."
            )
        assert settings.jira_base_url is not None
        assert settings.jira_email is not None
        assert settings.jira_api_token is not None

        self._settings = settings
        self._acceptance_field = settings.jira_acceptance_criteria_field_id
        self._owns_http = http is None
        if http is None:
            token = settings.jira_api_token.get_secret_value()
            self._http = JiraHttpClient(
                settings.jira_base_url,
                auth=httpx.BasicAuth(settings.jira_email, token),
            )
        else:
            self._http = http

    def close(self) -> None:
        if self._owns_http:
            self._http.close()

    def search_issues(
        self,
        jql: str,
        *,
        max_issues: int | None = None,
        page_size: int = DEFAULT_PAGE_SIZE,
    ) -> list[JiraReleaseTicket]:
        fields = list(_BASE_FIELDS)
        if self._acceptance_field and self._acceptance_field not in fields:
            fields.append(self._acceptance_field)

        logger.info(
            "jira_search_issues",
            jql=jql,
            max_issues=max_issues,
            page_size=page_size,
        )

        tickets: list[JiraReleaseTicket] = []
        for raw_issue in paginate_search_issues(
            self._http,
            jql=jql,
            fields=fields,
            page_size=page_size,
            max_issues=max_issues,
        ):
            ticket = map_issue_fields(
                raw_issue,
                acceptance_criteria_field_id=self._acceptance_field,
            )
            ticket.comments = self._fetch_comments(ticket.key)
            ticket.changelog = self._fetch_changelog(ticket.key)
            tickets.append(ticket)

        logger.info("jira_search_complete", issue_count=len(tickets))
        return tickets

    def _fetch_comments(self, issue_key: str) -> list[JiraComment]:
        comments: list[JiraComment] = []
        for raw in paginate_start_at(
            self._http,
            f"issue/{issue_key}/comment",
            items_key="comments",
        ):
            comments.append(JiraComment.from_api(raw))
        return comments

    def _fetch_changelog(self, issue_key: str) -> list[JiraChangelogEntry]:
        entries: list[JiraChangelogEntry] = []
        for raw in paginate_start_at(
            self._http,
            f"issue/{issue_key}/changelog",
            items_key="histories",
        ):
            entries.append(JiraChangelogEntry.from_api(raw))
        return entries


def build_jira_client(settings: Settings) -> JiraReadOnlyClient | None:
    if not settings.jira_configured:
        return None
    return JiraReadOnlyClient(settings)