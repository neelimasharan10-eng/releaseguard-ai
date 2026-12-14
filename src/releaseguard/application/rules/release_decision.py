"""Deterministic synthesis rules for final release decision."""

from __future__ import annotations

from releaseguard.application.rules.models import FindingSeverity, RuleFinding, RuleSnapshot

AGENT_ID = "release_decision"


def evaluate_release_decision(prior_snapshots: list[RuleSnapshot]) -> RuleSnapshot:
    findings: list[RuleFinding] = []
    blockers: list[RuleFinding] = []
    warnings: list[RuleFinding] = []

    for snapshot in prior_snapshots:
        for finding in snapshot.findings:
            if not finding.passed and finding.severity == FindingSeverity.BLOCKER:
                blockers.append(finding)
            elif not finding.passed and finding.severity == FindingSeverity.WARNING:
                warnings.append(finding)

    if blockers:
        findings.append(
            RuleFinding(
                rule_id="aggregate-blockers",
                title="Cross-agent blockers",
                passed=False,
                severity=FindingSeverity.BLOCKER,
                message=f"{len(blockers)} blocker finding(s) across specialised agents",
                evidence_refs=_unique_refs(blockers),
            )
        )
    else:
        findings.append(
            RuleFinding(
                rule_id="aggregate-blockers",
                title="Cross-agent blockers",
                passed=True,
                severity=FindingSeverity.INFO,
                message="No blocker findings from specialised agents",
                evidence_refs=["orchestrator:agents"],
            )
        )

    if warnings:
        findings.append(
            RuleFinding(
                rule_id="aggregate-warnings",
                title="Cross-agent warnings",
                passed=False,
                severity=FindingSeverity.WARNING,
                message=f"{len(warnings)} warning finding(s) require acknowledgement",
                evidence_refs=_unique_refs(warnings),
            )
        )

    return RuleSnapshot(agent_id=AGENT_ID, findings=findings)


def _unique_refs(findings: list[RuleFinding]) -> list[str]:
    seen: set[str] = set()
    refs: list[str] = []
    for finding in findings:
        for ref in finding.evidence_refs:
            if ref not in seen:
                seen.add(ref)
                refs.append(ref)
    return refs