from datetime import UTC, datetime

from releaseguard.application.orchestrator.schema import (
    AgentOutputEnvelope,
    ConsolidatedReleaseReport,
)
from releaseguard.application.rules.models import FindingSeverity, RuleFinding
from releaseguard.dashboard.analysis.risk import compute_risk_score
from releaseguard.domain.entities import ReadinessStatus


def _report(**kwargs) -> ConsolidatedReleaseReport:
    defaults = dict(
        release_id="r1",
        version="1.0",
        overall_status=ReadinessStatus.NOT_READY,
        evaluated_at=datetime.now(UTC),
        findings=[],
        evidence_refs=[],
        agent_outputs=[],
        summary="",
    )
    defaults.update(kwargs)
    return ConsolidatedReleaseReport(**defaults)


def test_risk_score_not_ready_base_and_blockers() -> None:
    finding = RuleFinding(
        rule_id="x",
        title="t",
        passed=False,
        severity=FindingSeverity.BLOCKER,
        message="blocked",
        evidence_refs=["spec:gate"],
    )
    report = _report(findings=[finding])
    breakdown = compute_risk_score(report)
    assert breakdown.base_from_status == 70
    assert breakdown.blocker_penalty == 8
    assert breakdown.score == 78


def test_risk_score_defect_and_governance_penalties() -> None:
    report = _report(
        overall_status=ReadinessStatus.AT_RISK,
        agent_outputs=[
            AgentOutputEnvelope(
                agent_id="defect_risk",
                output={"high_severity_open": 2},
            ),
            AgentOutputEnvelope(
                agent_id="governance",
                output={"policy_violations": ["missing approval"]},
            ),
        ],
    )
    breakdown = compute_risk_score(report)
    assert breakdown.base_from_status == 45
    assert breakdown.defect_penalty == 6
    assert breakdown.governance_penalty == 2
    assert breakdown.score == 53


def test_risk_score_capped_at_100() -> None:
    findings = [
        RuleFinding(
            rule_id=f"r{i}",
            title="t",
            passed=False,
            severity=FindingSeverity.BLOCKER,
            message="m",
            evidence_refs=["ref"],
        )
        for i in range(10)
    ]
    breakdown = compute_risk_score(_report(findings=findings))
    assert breakdown.score == 100