from releaseguard.application.agents.base_runner import BaseSpecialisedAgentRunner
from releaseguard.application.agents.context import AgentRunContext
from releaseguard.application.agents.development_handover import prompt as prompt_module
from releaseguard.application.agents.development_handover.schema import (
    DevelopmentHandoverLlmInsights,
    DevelopmentHandoverOutput,
)
from releaseguard.application.rules import development_handover as handover_rules
from releaseguard.application.rules.models import FindingSeverity
from releaseguard.domain.ports import LlmAnalyzer


class DevelopmentHandoverAgent(BaseSpecialisedAgentRunner):
    def __init__(self, llm_analyzer: LlmAnalyzer) -> None:
        super().__init__(
            agent_id=handover_rules.AGENT_ID,
            system_prompt=prompt_module.SYSTEM_PROMPT,
            rules_fn=lambda ctx: handover_rules.evaluate_development_handover(ctx.spec),
            output_model=DevelopmentHandoverOutput,
            llm_analyzer=llm_analyzer,
            llm_insights_model=DevelopmentHandoverLlmInsights,
        )

    def _assemble_output(self, context, rule_snapshot, llm_insights):
        missing = [
            f.message
            for f in rule_snapshot.findings
            if not f.passed and f.severity != FindingSeverity.INFO
        ]
        complete = not any(
            not f.passed and f.severity == FindingSeverity.BLOCKER for f in rule_snapshot.findings
        )
        return DevelopmentHandoverOutput(
            handover_complete=complete,
            missing_items=missing,
            rule_snapshot=rule_snapshot,
            llm_insights=llm_insights,
        )


def build_development_handover_agent(llm_analyzer: LlmAnalyzer) -> DevelopmentHandoverAgent:
    return DevelopmentHandoverAgent(llm_analyzer)