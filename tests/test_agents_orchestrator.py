import pytest

from releaseguard.application.agents.context import AgentRunContext, JiraIssueBundle
from releaseguard.application.agents.defect_risk.runner import build_defect_risk_agent
from releaseguard.application.agents.defect_risk.schema import DefectRiskOutput, DefectTrend
from releaseguard.application.agents.development_handover.prompt import SYSTEM_PROMPT as HANDOVER_PROMPT
from releaseguard.application.agents.development_handover.runner import build_development_handover_agent
from releaseguard.application.agents.development_handover.schema import DevelopmentHandoverOutput
from releaseguard.application.agents.release_decision.schema import ReleaseRecommendation
from releaseguard.application.models import ReleaseSpecification
from releaseguard.application.orchestrator.orchestrator import ReleaseReadinessOrchestrator
from releaseguard.application.rules.development_handover import evaluate_development_handover
from releaseguard.domain.entities import ReadinessStatus
from releaseguard.infrastructure.llm.stub import StubLlmAnalyzer
from tests.fixtures.jira_issues import done_test_task, open_high_bug


def _demo_spec(**overrides) -> ReleaseSpecification:
    base = ReleaseSpecification(
        release_id="rg-demo-2025-12",
        version="1.0.0-rc1",
        quality_gates=[
            {
                "id": "unit-tests",
                "name": "Unit test pass rate",
                "required": True,
                "acceptance_criteria": ["Coverage >= 80%"],
            }
        ],
        artifacts=[{"name": "api-service", "version": "1.0.0-rc1"}],
        metadata={
            "owner": "qa-platform",
            "team": "release-engineering",
            "tags": ["runbook:deploy-api", "change-control-approved", "external-dep:redis"],
        },
    )
    if overrides:
        return base.model_copy(update=overrides)
    return base


@pytest.mark.asyncio
async def test_development_handover_rules_only() -> None:
    llm = StubLlmAnalyzer()
    agent = build_development_handover_agent(llm)
    output = await agent.run(AgentRunContext(spec=_demo_spec()))
    assert isinstance(output, DevelopmentHandoverOutput)
    assert output.handover_complete is True
    assert HANDOVER_PROMPT
    assert all(f.evidence_refs for f in output.rule_snapshot.findings)


@pytest.mark.asyncio
async def test_defect_risk_detects_open_bug() -> None:
    agent = build_defect_risk_agent(StubLlmAnalyzer())
    ctx = AgentRunContext(
        spec=_demo_spec(),
        jira=JiraIssueBundle(issues=[open_high_bug(), done_test_task()]),
    )
    output = await agent.run(ctx)
    assert isinstance(output, DefectRiskOutput)
    assert output.open_defect_count == 1
    assert output.high_severity_open == 1
    assert output.trend == DefectTrend.WORSENING
    assert any("jira:PROJ-123" in ref for f in output.rule_snapshot.findings for ref in f.evidence_refs)


@pytest.mark.asyncio
async def test_orchestrator_integration_no_live_services() -> None:
    orchestrator = ReleaseReadinessOrchestrator(llm_analyzer=StubLlmAnalyzer())
    report = await orchestrator.orchestrate(
        _demo_spec(),
        jira_issues=[open_high_bug()],
    )
    assert report.release_id == "rg-demo-2025-12"
    assert len(report.agent_outputs) == 6
    assert report.evidence_refs
    assert all(f.evidence_refs for f in report.findings)
    decision = next(o for o in report.agent_outputs if o.agent_id == "release_decision")
    assert decision.output["recommendation"] == ReleaseRecommendation.NO_GO.value
    assert report.overall_status == ReadinessStatus.NOT_READY


def test_rule_evaluator_has_refs() -> None:
    snap = evaluate_development_handover(_demo_spec())
    assert snap.findings
    assert all(f.evidence_refs for f in snap.findings)


def test_orchestrate_api(client) -> None:
    response = client.post(
        "/api/v1/releases/orchestrate",
        json={"spec_path": "minimal-release.yaml"},
    )
    assert response.status_code == 200
    body = response.json()
    assert body["release_id"] == "rg-demo-2025-12"
    assert len(body["agent_outputs"]) == 6
    assert body["evidence_refs"]


def test_orchestrate_api_requires_input(client) -> None:
    response = client.post("/api/v1/releases/orchestrate", json={})
    assert response.status_code == 422