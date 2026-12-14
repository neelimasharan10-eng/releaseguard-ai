"""Pydantic output schema for Development Handover agent."""

from pydantic import BaseModel, Field

from releaseguard.application.rules.models import RuleSnapshot


class DevelopmentHandoverLlmInsights(BaseModel):
    narrative: str = ""
    key_risks: list[str] = Field(default_factory=list)
    highlights: list[str] = Field(default_factory=list)
    confidence: float = Field(default=0.0, ge=0.0, le=1.0)


class DevelopmentHandoverOutput(BaseModel):
    handover_complete: bool
    missing_items: list[str] = Field(default_factory=list)
    rule_snapshot: RuleSnapshot
    llm_insights: DevelopmentHandoverLlmInsights