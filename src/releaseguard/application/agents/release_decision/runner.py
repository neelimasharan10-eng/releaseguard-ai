from releaseguard.application.agents.base_runner import BaseSpecialisedAgentRunner
from releaseguard.application.agents.context import AgentRunContext
from releaseguard.application.agents.release_decision import prompt as prompt_module
from releaseguard.application.agents.release_decision.schema import (
    ReleaseDecisionLlmInsights,
    ReleaseDecisionOutput,
    ReleaseRecommendation,
)
from releaseguard.application.rules import release_decision as decision_rules
from releaseguard.application.rules.models import FindingSeverity, RuleSnapshot
from releaseguard.domain.ports import LlmAnalyzer


class ReleaseDecisionAgent(BaseSpecialisedAgentRunner):
    def __init__(self, llm_analyzer: LlmAnalyzer) -> None:
        super().__init__(
            agent_id=decision_rules.AGENT_ID,
            system_prompt=prompt_module.SYSTEM_PROMPT,
            rules_fn=self._rules_from_prior,
            output_model=ReleaseDecisionOutput,
            llm_analyzer=llm_analyzer,
            llm_insights_model=ReleaseDecisionLlmInsights,
        )

    def _rules_from_prior(self, context: AgentRunContext) -> RuleSnapshot:
        snapshots: list[RuleSnapshot] = []
        for output in context.prior_agent_outputs.values():
            snap = getattr(output, "rule_snapshot", None)
            if isinstance(snap, RuleSnapshot):
                snapshots.append(snap)
        return decision_rules.evaluate_release_decision(snapshots)

    def _assemble_output(self, context, rule_snapshot, llm_insights):
        blockers = [
            f.message
            for f in rule_snapshot.findings
            if not f.passed and f.severity == FindingSeverity.BLOCKER
        ]
        for snap in self._collect_prior_snapshots(context):
            blockers.extend(
                f.message
                for f in snap.findings
                if not f.passed and f.severity == FindingSeverity.BLOCKER
            )

        warnings = sum(
            1
            for snap in self._collect_prior_snapshots(context)
            for f in snap.findings
            if not f.passed and f.severity == FindingSeverity.WARNING
        )

        # INVARIANT: recommendation is derived only from deterministic rule findings.
        # LLM insights (including a malicious analyzer claiming "go") must never
        # override mandatory blockers from governance, gates, or critical defects.
        if blockers:
            recommendation = ReleaseRecommendation.NO_GO
        elif warnings:
            recommendation = ReleaseRecommendation.CONDITIONAL
        else:
            recommendation = ReleaseRecommendation.GO

        summaries: dict[str, str] = {}
        for agent_id, output in context.prior_agent_outputs.items():
            snap = getattr(output, "rule_snapshot", None)
            if snap is None:
                continue
            failed = sum(1 for f in snap.findings if not f.passed)
            summaries[agent_id] = f"{len(snap.findings)} finding(s), {failed} need attention"

        return ReleaseDecisionOutput(
            recommendation=recommendation,
            blockers=blockers,
            contributing_agent_summaries=summaries,
            rule_snapshot=rule_snapshot,
            llm_insights=llm_insights,
        )

    @staticmethod
    def _collect_prior_snapshots(context: AgentRunContext) -> list[RuleSnapshot]:
        snapshots: list[RuleSnapshot] = []
        for output in context.prior_agent_outputs.values():
            snap = getattr(output, "rule_snapshot", None)
            if isinstance(snap, RuleSnapshot):
                snapshots.append(snap)
        return snapshots


def build_release_decision_agent(llm_analyzer: LlmAnalyzer) -> ReleaseDecisionAgent:
    return ReleaseDecisionAgent(llm_analyzer)