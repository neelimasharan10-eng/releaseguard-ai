"""Pydantic models for release specifications and API payloads."""

from datetime import datetime
from enum import Enum
from typing import Annotated

from pydantic import BaseModel, Field, field_validator


class EnvironmentName(str, Enum):
    DEVELOPMENT = "development"
    STAGING = "staging"
    PRODUCTION = "production"


class QualityGateSpec(BaseModel):
    id: Annotated[str, Field(min_length=1, pattern=r"^[a-z][a-z0-9_-]*$")]
    name: str
    required: bool = True
    description: str | None = None
    # Placeholder for future AI/rule evaluation metadata
    acceptance_criteria: list[str] = Field(default_factory=list)


class ArtifactSpec(BaseModel):
    name: str
    version: str | None = None
    repository: str | None = None


class ReleaseMetadata(BaseModel):
    owner: str | None = None
    team: str | None = None
    target_date: datetime | None = None
    tags: list[str] = Field(default_factory=list)


class ReleaseSpecification(BaseModel):
    """YAML-backed release definition."""

    release_id: Annotated[str, Field(min_length=1)]
    version: Annotated[str, Field(min_length=1)]
    environment: EnvironmentName = EnvironmentName.STAGING
    metadata: ReleaseMetadata = Field(default_factory=ReleaseMetadata)
    artifacts: list[ArtifactSpec] = Field(default_factory=list)
    quality_gates: list[QualityGateSpec] = Field(min_length=1)

    @field_validator("quality_gates")
    @classmethod
    def unique_gate_ids(cls, gates: list[QualityGateSpec]) -> list[QualityGateSpec]:
        ids = [g.id for g in gates]
        if len(ids) != len(set(ids)):
            raise ValueError("quality_gates must have unique ids")
        return gates


class ReadinessCheckResponse(BaseModel):
    gate_id: str
    passed: bool
    message: str
    severity: str


class ReadinessReportResponse(BaseModel):
    release_id: str
    version: str
    status: str
    evaluated_at: datetime
    summary: str
    checks: list[ReadinessCheckResponse]


class JiraSearchIssuesRequest(BaseModel):
    jql: Annotated[str, Field(min_length=1)]
    max_issues: int | None = Field(default=None, ge=1, le=500)


class JiraUserResponse(BaseModel):
    account_id: str | None = None
    display_name: str | None = None
    email_address: str | None = None


class JiraIssueStatusResponse(BaseModel):
    id: str | None = None
    name: str | None = None
    category: str | None = None


class JiraNamedFieldResponse(BaseModel):
    id: str | None = None
    name: str | None = None


class JiraCommentResponse(BaseModel):
    id: str
    author: JiraUserResponse | None = None
    body_plain: str | None = None
    created: datetime | None = None
    updated: datetime | None = None


class JiraIssueLinkResponse(BaseModel):
    id: str | None = None
    link_type: str | None = None
    inward_issue_key: str | None = None
    outward_issue_key: str | None = None


class JiraChangelogItemResponse(BaseModel):
    field: str | None = None
    field_type: str | None = None
    from_string: str | None = None
    to_string: str | None = None


class JiraChangelogEntryResponse(BaseModel):
    id: str | None = None
    author: JiraUserResponse | None = None
    created: datetime | None = None
    items: list[JiraChangelogItemResponse] = Field(default_factory=list)


class JiraAttachmentResponse(BaseModel):
    id: str
    filename: str | None = None
    mime_type: str | None = None
    size: int | None = None
    content_url: str | None = None
    created: datetime | None = None
    author: JiraUserResponse | None = None


class JiraReleaseTicketResponse(BaseModel):
    key: str
    id: str | None = None
    summary: str | None = None
    description_plain: str | None = None
    status: JiraIssueStatusResponse | None = None
    priority: JiraNamedFieldResponse | None = None
    assignee: JiraUserResponse | None = None
    acceptance_criteria_plain: str | None = None
    comments: list[JiraCommentResponse] = Field(default_factory=list)
    issue_links: list[JiraIssueLinkResponse] = Field(default_factory=list)
    changelog: list[JiraChangelogEntryResponse] = Field(default_factory=list)
    attachments: list[JiraAttachmentResponse] = Field(default_factory=list)


class JiraSearchIssuesResponse(BaseModel):
    issues: list[JiraReleaseTicketResponse]
    count: int


class EvaluateReleaseRequest(BaseModel):
    spec_path: str | None = Field(
        default=None,
        description="Path to YAML spec relative to specs dir or absolute",
    )
    inline_spec: ReleaseSpecification | None = Field(
        default=None,
        description="Inline release specification (overrides spec_path when set)",
    )


class RuleFindingResponse(BaseModel):
    rule_id: str
    title: str
    passed: bool
    severity: str
    message: str
    evidence_refs: list[str] = Field(default_factory=list)


class AgentOutputEnvelopeResponse(BaseModel):
    agent_id: str
    output: dict


class ConsolidatedReleaseReportResponse(BaseModel):
    release_id: str
    version: str
    overall_status: str
    evaluated_at: datetime
    summary: str
    findings: list[RuleFindingResponse]
    evidence_refs: list[str]
    agent_outputs: list[AgentOutputEnvelopeResponse]


class OrchestrateReleaseRequest(BaseModel):
    spec_path: str | None = Field(
        default=None,
        description="Path to YAML spec relative to specs dir or absolute",
    )
    inline_spec: ReleaseSpecification | None = Field(
        default=None,
        description="Inline release specification (overrides spec_path when set)",
    )
    jql: str | None = Field(
        default=None,
        description="Optional JQL; issues fetched read-only when Jira is configured",
    )
    max_jira_issues: int | None = Field(default=None, ge=1, le=500)