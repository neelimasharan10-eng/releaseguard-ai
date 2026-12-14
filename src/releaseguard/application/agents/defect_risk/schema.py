from enum import Enum

from pydantic import BaseModel, Field

from releaseguard.application.rules.models import RuleSnapshot


class DefectTrend(str, Enum):
    STABLE = "stable"
    WORSENING = "worsening"
    IMPROVING = "improving"
    UNKNOWN = "unknown"


class DefectRiskLlmInsights(BaseModel):
    narrative: str = ""
    key_risks: list[str] = Field(default_factory=list)
    highlights: list[str] = Field(default_factory=list)
    confidence: float = Field(default=0.0, ge=0.0, le=1.0)


class DefectRiskOutput(BaseModel):
    open_defect_count: int
    high_severity_open: int
    trend: DefectTrend
    rule_snapshot: RuleSnapshot
    llm_insights: DefectRiskLlmInsights