"""Pydantic DTOs mapping Jira REST API JSON."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field

from releaseguard.infrastructure.jira.adf import adf_to_plain_text


class JiraUser(BaseModel):
    account_id: str | None = None
    display_name: str | None = None
    email_address: str | None = None

    @classmethod
    def from_api(cls, raw: dict[str, Any] | None) -> JiraUser | None:
        if not raw:
            return None
        return cls(
            account_id=raw.get("accountId"),
            display_name=raw.get("displayName"),
            email_address=raw.get("emailAddress"),
        )


class JiraNamedField(BaseModel):
    id: str | None = None
    name: str | None = None


class JiraIssueStatus(BaseModel):
    id: str | None = None
    name: str | None = None
    category: str | None = None

    @classmethod
    def from_api(cls, raw: dict[str, Any] | None) -> JiraIssueStatus | None:
        if not raw:
            return None
        category = raw.get("statusCategory") or {}
        return cls(
            id=raw.get("id"),
            name=raw.get("name"),
            category=category.get("name") if isinstance(category, dict) else None,
        )


class JiraComment(BaseModel):
    id: str
    author: JiraUser | None = None
    body_plain: str | None = None
    created: datetime | None = None
    updated: datetime | None = None

    @classmethod
    def from_api(cls, raw: dict[str, Any]) -> JiraComment:
        body = raw.get("body")
        return cls(
            id=str(raw.get("id", "")),
            author=JiraUser.from_api(raw.get("author")),
            body_plain=adf_to_plain_text(body),
            created=_parse_dt(raw.get("created")),
            updated=_parse_dt(raw.get("updated")),
        )


class JiraIssueLink(BaseModel):
    id: str | None = None
    link_type: str | None = None
    inward_issue_key: str | None = None
    outward_issue_key: str | None = None

    @classmethod
    def from_api(cls, raw: dict[str, Any]) -> JiraIssueLink:
        link_type = raw.get("type") or {}
        inward = raw.get("inwardIssue") or {}
        outward = raw.get("outwardIssue") or {}
        return cls(
            id=str(raw.get("id")) if raw.get("id") is not None else None,
            link_type=link_type.get("name") if isinstance(link_type, dict) else None,
            inward_issue_key=inward.get("key") if isinstance(inward, dict) else None,
            outward_issue_key=outward.get("key") if isinstance(outward, dict) else None,
        )


class JiraChangelogItem(BaseModel):
    field: str | None = None
    field_type: str | None = None
    from_string: str | None = None
    to_string: str | None = None

    @classmethod
    def from_api(cls, raw: dict[str, Any]) -> JiraChangelogItem:
        return cls(
            field=raw.get("field"),
            field_type=raw.get("fieldtype"),
            from_string=raw.get("fromString"),
            to_string=raw.get("toString"),
        )


class JiraChangelogEntry(BaseModel):
    id: str | None = None
    author: JiraUser | None = None
    created: datetime | None = None
    items: list[JiraChangelogItem] = Field(default_factory=list)

    @classmethod
    def from_api(cls, raw: dict[str, Any]) -> JiraChangelogEntry:
        items_raw = raw.get("items") or []
        return cls(
            id=str(raw.get("id")) if raw.get("id") is not None else None,
            author=JiraUser.from_api(raw.get("author")),
            created=_parse_dt(raw.get("created")),
            items=[JiraChangelogItem.from_api(i) for i in items_raw if isinstance(i, dict)],
        )


class JiraAttachment(BaseModel):
    id: str
    filename: str | None = None
    mime_type: str | None = None
    size: int | None = None
    content_url: str | None = None
    created: datetime | None = None
    author: JiraUser | None = None

    @classmethod
    def from_api(cls, raw: dict[str, Any]) -> JiraAttachment:
        return cls(
            id=str(raw.get("id", "")),
            filename=raw.get("filename"),
            mime_type=raw.get("mimeType"),
            size=raw.get("size"),
            content_url=raw.get("content"),
            created=_parse_dt(raw.get("created")),
            author=JiraUser.from_api(raw.get("author")),
        )


class JiraReleaseTicket(BaseModel):
    """Aggregated read model for a Jira issue relevant to release readiness."""

    key: str
    id: str | None = None
    summary: str | None = None
    description_plain: str | None = None
    status: JiraIssueStatus | None = None
    priority: JiraNamedField | None = None
    assignee: JiraUser | None = None
    acceptance_criteria_plain: str | None = None
    comments: list[JiraComment] = Field(default_factory=list)
    issue_links: list[JiraIssueLink] = Field(default_factory=list)
    changelog: list[JiraChangelogEntry] = Field(default_factory=list)
    attachments: list[JiraAttachment] = Field(default_factory=list)


def map_issue_fields(
    issue: dict[str, Any],
    *,
    acceptance_criteria_field_id: str | None,
) -> JiraReleaseTicket:
    key = str(issue.get("key", ""))
    fields = issue.get("fields") or {}
    if not isinstance(fields, dict):
        fields = {}

    priority_raw = fields.get("priority")
    priority = None
    if isinstance(priority_raw, dict):
        priority = JiraNamedField(id=priority_raw.get("id"), name=priority_raw.get("name"))

    acceptance: str | None = None
    if acceptance_criteria_field_id:
        ac_raw = fields.get(acceptance_criteria_field_id)
        acceptance = adf_to_plain_text(ac_raw)

    links_raw = fields.get("issuelinks") or []
    issue_links = [
        JiraIssueLink.from_api(link) for link in links_raw if isinstance(link, dict)
    ]

    attachments_raw = fields.get("attachment") or []
    attachments = [
        JiraAttachment.from_api(att) for att in attachments_raw if isinstance(att, dict)
    ]

    return JiraReleaseTicket(
        key=key,
        id=str(issue.get("id")) if issue.get("id") is not None else None,
        summary=fields.get("summary"),
        description_plain=adf_to_plain_text(fields.get("description")),
        status=JiraIssueStatus.from_api(fields.get("status")),
        priority=priority,
        assignee=JiraUser.from_api(fields.get("assignee")),
        acceptance_criteria_plain=acceptance,
        issue_links=issue_links,
        attachments=attachments,
    )


def _parse_dt(value: Any) -> datetime | None:
    if not value or not isinstance(value, str):
        return None
    try:
        if value.endswith("Z"):
            value = value[:-1] + "+00:00"
        return datetime.fromisoformat(value)
    except ValueError:
        return None