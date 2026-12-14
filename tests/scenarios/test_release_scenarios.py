"""Parametrized end-to-end scenarios (orchestrator + agents + rules, no live services)."""

from __future__ import annotations

import pytest

from releaseguard.application.agents.release_decision.schema import ReleaseRecommendation
from releaseguard.application.orchestrator.orchestrator import ReleaseReadinessOrchestrator
from releaseguard.application.rules.models import FindingSeverity
from releaseguard.domain.entities import ReadinessStatus
from releaseguard.evaluation.report import load_qa_lead_decisions
from releaseguard.infrastructure.llm.stub import StubLlmAnalyzer
from tests.fixtures.releases.loader import iter_scenarios, load_jira_issues, load_spec

_QA_GOLDEN = load_qa_lead_decisions()


def _scenario_ids() -> list[str]:
    return [str(entry["id"]) for entry in iter_scenarios()]


@pytest.mark.asyncio
@pytest.mark.parametrize("scenario_id", _scenario_ids())
async def test_orchestrator_scenario_matches_qa_golden(scenario_id: str) -> None:
    entry = next(e for e in iter_scenarios() if e["id"] == scenario_id)
    golden = _QA_GOLDEN[scenario_id]
    spec = load_spec(entry["spec"])
    jira_issues = load_jira_issues(entry.get("jira"))

    report = await ReleaseReadinessOrchestrator(llm_analyzer=StubLlmAnalyzer()).orchestrate(
        spec,
        jira_issues=jira_issues,
    )

    assert report.overall_status.value == golden["expected_decision"]
    assert all(f.evidence_refs for f in report.findings)
    decision_env = next(o for o in report.agent_outputs if o.agent_id == "release_decision")
    rec = decision_env.output["recommendation"]
    if report.overall_status == ReadinessStatus.READY:
        assert rec == ReleaseRecommendation.GO.value
    elif report.overall_status == ReadinessStatus.AT_RISK:
        assert rec == ReleaseRecommendation.CONDITIONAL.value
    else:
        assert rec == ReleaseRecommendation.NO_GO.value


@pytest.mark.asyncio
async def test_unknown_jira_mapping_emits_explicit_unknown_refs() -> None:
    entry = next(e for e in iter_scenarios() if e["id"] == "unknown-jira-mapping")
    spec = load_spec(entry["spec"])
    jira_issues = load_jira_issues(entry["jira"])
    report = await ReleaseReadinessOrchestrator(llm_analyzer=StubLlmAnalyzer()).orchestrate(
        spec,
        jira_issues=jira_issues,
    )
    refs = {ref for f in report.findings for ref in f.evidence_refs}
    assert any(":status:unknown" in ref or ":priority:unknown" in ref for ref in refs)
    mapping_findings = [f for f in report.findings if f.rule_id == "jira-field-mapping"]
    assert mapping_findings
    assert mapping_findings[0].severity == FindingSeverity.WARNING