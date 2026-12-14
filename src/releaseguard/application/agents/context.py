"""Shared context for specialised agent runs."""

from pydantic import BaseModel, Field

from releaseguard.application.models import ReleaseSpecification
from releaseguard.infrastructure.jira.models import JiraReleaseTicket


class JiraIssueBundle(BaseModel):
    issues: list[JiraReleaseTicket] = Field(default_factory=list)


class AgentRunContext(BaseModel):
    spec: ReleaseSpecification
    jira: JiraIssueBundle = Field(default_factory=JiraIssueBundle)
    prior_agent_outputs: dict[str, BaseModel] = Field(default_factory=dict)

    model_config = {"arbitrary_types_allowed": True}  # BaseModel outputs in prior_agent_outputs