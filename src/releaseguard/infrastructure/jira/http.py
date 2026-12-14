"""Read-only HTTP transport with retries for Jira Cloud REST API."""

from __future__ import annotations

import time
from typing import Any
from urllib.parse import urljoin

import httpx

from releaseguard.infrastructure.jira.errors import (
    JiraAuthError,
    JiraRateLimitError,
    JiraReadOnlyViolation,
    JiraResponseError,
)
from releaseguard.infrastructure.logging import get_logger

logger = get_logger(__name__)

_RETRYABLE_STATUS = {429, 500, 502, 503, 504}
_MAX_ATTEMPTS = 5
_BASE_BACKOFF_SECONDS = 0.5


class JiraHttpClient:
    """GET-only wrapper around httpx with exponential backoff."""

    def __init__(
        self,
        base_url: str,
        auth: httpx.BasicAuth,
        *,
        timeout: float = 30.0,
    ) -> None:
        normalized = base_url.rstrip("/") + "/"
        self._api_root = urljoin(normalized, "rest/api/3/")
        self._client = httpx.Client(
            auth=auth,
            timeout=httpx.Timeout(timeout),
            headers={"Accept": "application/json"},
        )

    def close(self) -> None:
        self._client.close()

    def __enter__(self) -> JiraHttpClient:
        return self

    def __exit__(self, *args: object) -> None:
        self.close()

    def get(self, path: str, *, params: dict[str, Any] | None = None) -> dict[str, Any]:
        return self._request("GET", path, params=params)

    def head(self, path: str, *, params: dict[str, Any] | None = None) -> None:
        self._request("HEAD", path, params=params, expect_json=False)

    def _request(
        self,
        method: str,
        path: str,
        *,
        params: dict[str, Any] | None = None,
        expect_json: bool = True,
    ) -> dict[str, Any]:
        upper = method.upper()
        if upper not in ("GET", "HEAD"):
            logger.warning("jira_readonly_violation", method=upper, path=path)
            raise JiraReadOnlyViolation(f"Read-only Jira client rejects HTTP {upper}")

        url = urljoin(self._api_root, path.lstrip("/"))
        last_error: Exception | None = None

        for attempt in range(1, _MAX_ATTEMPTS + 1):
            try:
                response = self._client.request(upper, url, params=params)
            except httpx.TimeoutException as exc:
                last_error = exc
                delay = _backoff_delay(attempt, None)
                logger.warning(
                    "jira_request_timeout",
                    method=upper,
                    path=path,
                    attempt=attempt,
                    delay_seconds=delay,
                )
                if attempt >= _MAX_ATTEMPTS:
                    raise JiraResponseError(f"Jira request timed out: {path}") from exc
                time.sleep(delay)
                continue
            except httpx.HTTPError as exc:
                raise JiraResponseError(f"Jira HTTP error: {exc}") from exc

            if response.status_code in (401, 403):
                raise JiraAuthError(
                    f"Jira auth failed ({response.status_code}) for {path}: {response.text[:200]}"
                )

            if response.status_code == 429:
                retry_after = _parse_retry_after(response)
                if attempt >= _MAX_ATTEMPTS:
                    raise JiraRateLimitError("Jira rate limit exceeded", retry_after=retry_after)
                delay = retry_after if retry_after is not None else _backoff_delay(attempt, None)
                logger.warning(
                    "jira_rate_limited",
                    path=path,
                    attempt=attempt,
                    delay_seconds=delay,
                )
                time.sleep(delay)
                continue

            if response.status_code in _RETRYABLE_STATUS:
                if attempt >= _MAX_ATTEMPTS:
                    raise JiraResponseError(
                        f"Jira server error {response.status_code} for {path}",
                        status_code=response.status_code,
                    )
                delay = _backoff_delay(attempt, response)
                logger.warning(
                    "jira_retryable_error",
                    status_code=response.status_code,
                    path=path,
                    attempt=attempt,
                    delay_seconds=delay,
                )
                time.sleep(delay)
                continue

            if response.status_code >= 400:
                raise JiraResponseError(
                    f"Jira error {response.status_code} for {path}: {response.text[:300]}",
                    status_code=response.status_code,
                )

            if not expect_json or upper == "HEAD":
                return {}

            data = response.json()
            if not isinstance(data, dict):
                raise JiraResponseError(f"Unexpected Jira response type for {path}")
            return data

        raise JiraResponseError(f"Jira request failed for {path}") from last_error


def _parse_retry_after(response: httpx.Response) -> float | None:
    raw = response.headers.get("Retry-After")
    if not raw:
        return None
    try:
        return float(raw)
    except ValueError:
        return None


def _backoff_delay(attempt: int, response: httpx.Response | None) -> float:
    if response is not None:
        parsed = _parse_retry_after(response)
        if parsed is not None:
            return parsed
    return _BASE_BACKOFF_SECONDS * (2 ** (attempt - 1))