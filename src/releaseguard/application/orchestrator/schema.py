"""Consolidated orchestrator report models."""

from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field

from releaseguard.application.rules.models import RuleFinding
from releaseguard.domain.entities import ReadinessStatus


class AgentOutputEnvelope(BaseModel):
    agent_id: str
    output: dict[str, Any]


class ConsolidatedReleaseReport(BaseModel):
    release_id: str
    version: str
    overall_status: ReadinessStatus
    evaluated_at: datetime
    findings: list[RuleFinding] = Field(default_factory=list)
    evidence_refs: list[str] = Field(default_factory=list)
    agent_outputs: list[AgentOutputEnvelope] = Field(default_factory=list)
    summary: str = ""