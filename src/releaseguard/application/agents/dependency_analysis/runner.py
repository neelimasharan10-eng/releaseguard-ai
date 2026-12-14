from releaseguard.application.agents.base_runner import BaseSpecialisedAgentRunner
from releaseguard.application.agents.dependency_analysis import prompt as prompt_module
from releaseguard.application.agents.dependency_analysis.schema import (
    DependencyAnalysisLlmInsights,
    DependencyAnalysisOutput,
)
from releaseguard.application.rules import dependency_analysis as dep_rules
from releaseguard.domain.ports import LlmAnalyzer


class DependencyAnalysisAgent(BaseSpecialisedAgentRunner):
    def __init__(self, llm_analyzer: LlmAnalyzer) -> None:
        super().__init__(
            agent_id=dep_rules.AGENT_ID,
            system_prompt=prompt_module.SYSTEM_PROMPT,
            rules_fn=lambda ctx: dep_rules.evaluate_dependency_analysis(ctx.spec),
            output_model=DependencyAnalysisOutput,
            llm_analyzer=llm_analyzer,
            llm_insights_model=DependencyAnalysisLlmInsights,
        )

    def _assemble_output(self, context, rule_snapshot, llm_insights):
        unpinned = [
            a.name
            for a in context.spec.artifacts
            if not a.version or not str(a.version).strip()
        ]
        pinned = len(context.spec.artifacts) - len(unpinned)
        external = [t for t in context.spec.metadata.tags if t.startswith("external-dep:")]
        return DependencyAnalysisOutput(
            pinned_artifact_count=pinned,
            unpinned_artifacts=unpinned,
            external_dependency_flags=external,
            rule_snapshot=rule_snapshot,
            llm_insights=llm_insights,
        )


def build_dependency_analysis_agent(llm_analyzer: LlmAnalyzer) -> DependencyAnalysisAgent:
    return DependencyAnalysisAgent(llm_analyzer)