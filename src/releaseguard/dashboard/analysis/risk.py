"""Risk score derivation from orchestrator outputs."""

from __future__ import annotations

from dataclasses import dataclass

from releaseguard.application.orchestrator.schema import ConsolidatedReleaseReport
from releaseguard.application.rules.models import FindingSeverity
from releaseguard.domain.entities import ReadinessStatus

STATUS_BASE_SCORE: dict[ReadinessStatus, int] = {
    ReadinessStatus.READY: 15,
    ReadinessStatus.AT_RISK: 45,
    ReadinessStatus.NOT_READY: 70,
}

RISK_FORMULA_RULES: list[str] = [
    "Start from overall readiness status base: READY=15, AT_RISK=45, NOT_READY=70.",
    "Add +8 per failed rule finding with blocker severity.",
    "Add +4 per failed rule finding with warning severity.",
    "Add +3 per open high-severity defect (defect_risk agent output).",
    "Add +2 per governance policy violation string.",
    "Cap final score at 100 (higher = more release risk).",
]


@dataclass(frozen=True)
class RiskBreakdown:
    score: int
    status: ReadinessStatus
    base_from_status: int
    blocker_penalty: int
    warning_penalty: int
    defect_penalty: int
    governance_penalty: int


def compute_risk_score(report: ConsolidatedReleaseReport) -> RiskBreakdown:
    base = STATUS_BASE_SCORE.get(report.overall_status, 50)
    blocker_penalty = 0
    warning_penalty = 0
    for finding in report.findings:
        if finding.passed:
            continue
        if finding.severity == FindingSeverity.BLOCKER:
            blocker_penalty += 8
        elif finding.severity == FindingSeverity.WARNING:
            warning_penalty += 4

    defect_penalty = _defect_penalty(report)
    governance_penalty = _governance_penalty(report)

    raw = base + blocker_penalty + warning_penalty + defect_penalty + governance_penalty
    score = min(100, raw)
    return RiskBreakdown(
        score=score,
        status=report.overall_status,
        base_from_status=base,
        blocker_penalty=blocker_penalty,
        warning_penalty=warning_penalty,
        defect_penalty=defect_penalty,
        governance_penalty=governance_penalty,
    )


def _agent_output(report: ConsolidatedReleaseReport, agent_id: str) -> dict | None:
    for envelope in report.agent_outputs:
        if envelope.agent_id == agent_id:
            return envelope.output
    return None


def _defect_penalty(report: ConsolidatedReleaseReport) -> int:
    output = _agent_output(report, "defect_risk")
    if not output:
        return 0
    high = int(output.get("high_severity_open") or 0)
    return high * 3


def _governance_penalty(report: ConsolidatedReleaseReport) -> int:
    output = _agent_output(report, "governance")
    if not output:
        return 0
    violations = output.get("policy_violations") or []
    return len(violations) * 2