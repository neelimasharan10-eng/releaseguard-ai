"""Jira client errors."""

from releaseguard.infrastructure.errors import ReleaseGuardError


class JiraError(ReleaseGuardError):
    """Base error for Jira API client failures."""


class JiraNotConfiguredError(JiraError):
    """Jira settings are incomplete; client cannot run."""


class JiraAuthError(JiraError):
    """Authentication or authorization failed (401/403)."""


class JiraRateLimitError(JiraError):
    """Rate limited by Jira (429)."""

    def __init__(self, message: str, retry_after: float | None = None) -> None:
        super().__init__(message)
        self.retry_after = retry_after


class JiraResponseError(JiraError):
    """Unexpected HTTP response from Jira."""

    def __init__(self, message: str, status_code: int | None = None) -> None:
        super().__init__(message)
        self.status_code = status_code


class JiraReadOnlyViolation(JiraError):
    """Attempted a mutating HTTP method against Jira."""