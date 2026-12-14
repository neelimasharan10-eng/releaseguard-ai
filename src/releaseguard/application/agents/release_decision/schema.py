from enum import Enum

from pydantic import BaseModel, Field

from releaseguard.application.rules.models import RuleSnapshot


class ReleaseRecommendation(str, Enum):
    GO = "go"
    NO_GO = "no_go"
    CONDITIONAL = "conditional"


class ReleaseDecisionLlmInsights(BaseModel):
    narrative: str = ""
    key_risks: list[str] = Field(default_factory=list)
    highlights: list[str] = Field(default_factory=list)
    confidence: float = Field(default=0.0, ge=0.0, le=1.0)


class ReleaseDecisionOutput(BaseModel):
    recommendation: ReleaseRecommendation
    blockers: list[str] = Field(default_factory=list)
    contributing_agent_summaries: dict[str, str] = Field(default_factory=dict)
    rule_snapshot: RuleSnapshot
    llm_insights: ReleaseDecisionLlmInsights