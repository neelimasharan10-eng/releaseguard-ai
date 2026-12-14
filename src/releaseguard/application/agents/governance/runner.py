from releaseguard.application.agents.base_runner import BaseSpecialisedAgentRunner
from releaseguard.application.agents.governance import prompt as prompt_module
from releaseguard.application.agents.governance.schema import (
    GovernanceLlmInsights,
    GovernanceOutput,
)
from releaseguard.application.rules import governance as governance_rules
from releaseguard.application.rules.models import FindingSeverity
from releaseguard.domain.ports import LlmAnalyzer


class GovernanceAgent(BaseSpecialisedAgentRunner):
    def __init__(self, llm_analyzer: LlmAnalyzer) -> None:
        super().__init__(
            agent_id=governance_rules.AGENT_ID,
            system_prompt=prompt_module.SYSTEM_PROMPT,
            rules_fn=lambda ctx: governance_rules.evaluate_governance(ctx.spec),
            output_model=GovernanceOutput,
            llm_analyzer=llm_analyzer,
            llm_insights_model=GovernanceLlmInsights,
        )

    def _assemble_output(self, context, rule_snapshot, llm_insights):
        violations = [
            f.message
            for f in rule_snapshot.findings
            if not f.passed and f.severity != FindingSeverity.INFO
        ]
        approvals_satisfied = not any(
            not f.passed and f.rule_id == "change-control-approval"
            for f in rule_snapshot.findings
        )
        return GovernanceOutput(
            approvals_satisfied=approvals_satisfied,
            policy_violations=violations,
            rule_snapshot=rule_snapshot,
            llm_insights=llm_insights,
        )


def build_governance_agent(llm_analyzer: LlmAnalyzer) -> GovernanceAgent:
    return GovernanceAgent(llm_analyzer)