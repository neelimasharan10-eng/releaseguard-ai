from releaseguard.application.agents.base_runner import BaseSpecialisedAgentRunner
from releaseguard.application.agents.qa_readiness import prompt as prompt_module
from releaseguard.application.agents.qa_readiness.schema import (
    QaReadinessLlmInsights,
    QaReadinessOutput,
)
from releaseguard.application.rules import qa_readiness as qa_rules
from releaseguard.application.rules.models import FindingSeverity
from releaseguard.domain.ports import LlmAnalyzer


class QaReadinessAgent(BaseSpecialisedAgentRunner):
    def __init__(self, llm_analyzer: LlmAnalyzer) -> None:
        super().__init__(
            agent_id=qa_rules.AGENT_ID,
            system_prompt=prompt_module.SYSTEM_PROMPT,
            rules_fn=lambda ctx: qa_rules.evaluate_qa_readiness(ctx.spec, ctx.jira),
            output_model=QaReadinessOutput,
            llm_analyzer=llm_analyzer,
            llm_insights_model=QaReadinessLlmInsights,
        )

    def _assemble_output(self, context, rule_snapshot, llm_insights):
        gates_aligned = not any(
            not f.passed and f.severity == FindingSeverity.BLOCKER for f in rule_snapshot.findings
        )
        coverage_signals = [
            c for gate in context.spec.quality_gates for c in gate.acceptance_criteria
        ]
        return QaReadinessOutput(
            gates_aligned=gates_aligned,
            coverage_signals=coverage_signals,
            rule_snapshot=rule_snapshot,
            llm_insights=llm_insights,
        )


def build_qa_readiness_agent(llm_analyzer: LlmAnalyzer) -> QaReadinessAgent:
    return QaReadinessAgent(llm_analyzer)