from pydantic import BaseModel, Field

from releaseguard.application.rules.models import RuleSnapshot


class GovernanceLlmInsights(BaseModel):
    narrative: str = ""
    key_risks: list[str] = Field(default_factory=list)
    highlights: list[str] = Field(default_factory=list)
    confidence: float = Field(default=0.0, ge=0.0, le=1.0)


class GovernanceOutput(BaseModel):
    approvals_satisfied: bool
    policy_violations: list[str] = Field(default_factory=list)
    rule_snapshot: RuleSnapshot
    llm_insights: GovernanceLlmInsights