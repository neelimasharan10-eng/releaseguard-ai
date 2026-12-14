from pydantic import BaseModel, Field

from releaseguard.application.rules.models import RuleSnapshot


class DependencyAnalysisLlmInsights(BaseModel):
    narrative: str = ""
    key_risks: list[str] = Field(default_factory=list)
    highlights: list[str] = Field(default_factory=list)
    confidence: float = Field(default=0.0, ge=0.0, le=1.0)


class DependencyAnalysisOutput(BaseModel):
    pinned_artifact_count: int
    unpinned_artifacts: list[str] = Field(default_factory=list)
    external_dependency_flags: list[str] = Field(default_factory=list)
    rule_snapshot: RuleSnapshot
    llm_insights: DependencyAnalysisLlmInsights