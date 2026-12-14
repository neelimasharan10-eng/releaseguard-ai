from releaseguard.application.agents.base_runner import BaseSpecialisedAgentRunner, count_open_defects
from releaseguard.application.agents.defect_risk import prompt as prompt_module
from releaseguard.application.agents.defect_risk.schema import (
    DefectRiskLlmInsights,
    DefectRiskOutput,
    DefectTrend,
)
from releaseguard.application.rules import defect_risk as defect_rules
from releaseguard.application.rules.models import FindingSeverity
from releaseguard.domain.ports import LlmAnalyzer


class DefectRiskAgent(BaseSpecialisedAgentRunner):
    def __init__(self, llm_analyzer: LlmAnalyzer) -> None:
        super().__init__(
            agent_id=defect_rules.AGENT_ID,
            system_prompt=prompt_module.SYSTEM_PROMPT,
            rules_fn=lambda ctx: defect_rules.evaluate_defect_risk(ctx.jira),
            output_model=DefectRiskOutput,
            llm_analyzer=llm_analyzer,
            llm_insights_model=DefectRiskLlmInsights,
        )

    def _assemble_output(self, context, rule_snapshot, llm_insights):
        open_count, high_open = count_open_defects(context)
        trend = DefectTrend.UNKNOWN
        if not context.jira.issues:
            trend = DefectTrend.STABLE
        elif any(
            f.rule_id == "defect-trend" and not f.passed for f in rule_snapshot.findings
        ):
            trend = DefectTrend.WORSENING
        elif open_count == 0:
            trend = DefectTrend.IMPROVING
        else:
            trend = DefectTrend.STABLE

        return DefectRiskOutput(
            open_defect_count=open_count,
            high_severity_open=high_open,
            trend=trend,
            rule_snapshot=rule_snapshot,
            llm_insights=llm_insights,
        )


def build_defect_risk_agent(llm_analyzer: LlmAnalyzer) -> DefectRiskAgent:
    return DefectRiskAgent(llm_analyzer)