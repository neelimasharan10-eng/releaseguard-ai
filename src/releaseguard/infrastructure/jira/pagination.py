"""Pagination helpers for Jira REST list endpoints."""

from __future__ import annotations

from collections.abc import Iterator
from typing import Any, TypeVar

from releaseguard.infrastructure.jira.http import JiraHttpClient

T = TypeVar("T")

DEFAULT_PAGE_SIZE = 50


def paginate_start_at(
    http: JiraHttpClient,
    path: str,
    *,
    params: dict[str, Any] | None = None,
    items_key: str = "values",
    page_size: int = DEFAULT_PAGE_SIZE,
) -> Iterator[dict[str, Any]]:
    """Yield raw items from APIs using startAt/maxResults/total."""
    base_params = dict(params or {})
    start_at = 0
    total: int | None = None

    while total is None or start_at < total:
        page_params = {**base_params, "startAt": start_at, "maxResults": page_size}
        payload = http.get(path, params=page_params)
        batch = payload.get(items_key)
        if not isinstance(batch, list):
            batch = payload.get("comments")
        if not isinstance(batch, list):
            batch = payload.get("histories")
        if not isinstance(batch, list):
            batch = []

        for item in batch:
            if isinstance(item, dict):
                yield item

        if total is None:
            raw_total = payload.get("total")
            total = int(raw_total) if raw_total is not None else len(batch)

        start_at += len(batch)
        if not batch:
            break


def paginate_search_issues(
    http: JiraHttpClient,
    *,
    jql: str,
    fields: list[str],
    page_size: int = DEFAULT_PAGE_SIZE,
    max_issues: int | None = None,
) -> Iterator[dict[str, Any]]:
    """Paginate GET /search until exhausted or max_issues reached."""
    start_at = 0
    total: int | None = None
    yielded = 0
    fields_param = ",".join(fields)

    while total is None or start_at < total:
        if max_issues is not None and yielded >= max_issues:
            break
        page_size_eff = page_size
        if max_issues is not None:
            page_size_eff = min(page_size, max_issues - yielded)

        payload = http.get(
            "search",
            params={
                "jql": jql,
                "startAt": start_at,
                "maxResults": page_size_eff,
                "fields": fields_param,
            },
        )
        issues = payload.get("issues") or []
        if not isinstance(issues, list):
            issues = []

        for issue in issues:
            if isinstance(issue, dict):
                yield issue
                yielded += 1
                if max_issues is not None and yielded >= max_issues:
                    return

        if total is None:
            raw_total = payload.get("total")
            total = int(raw_total) if raw_total is not None else len(issues)

        start_at += len(issues)
        if not issues:
            break