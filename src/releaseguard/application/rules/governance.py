"""Governance, approvals, and change-control policy rules."""

from __future__ import annotations

from releaseguard.application.models import EnvironmentName, ReleaseSpecification
from releaseguard.application.rules.models import FindingSeverity, RuleFinding, RuleSnapshot

AGENT_ID = "governance"

_APPROVAL_TAG = "change-control-approved"
_EMERGENCY_TAG = "emergency-change"


def evaluate_governance(spec: ReleaseSpecification) -> RuleSnapshot:
    findings: list[RuleFinding] = []
    tags = {t.lower() for t in spec.metadata.tags}

    if _APPROVAL_TAG in tags:
        findings.append(
            RuleFinding(
                rule_id="change-control-approval",
                title="Change control approval",
                passed=True,
                severity=FindingSeverity.INFO,
                message="Change control approval tag present",
                evidence_refs=["release_spec:metadata.tags:change-control-approved"],
            )
        )
    else:
        sev = (
            FindingSeverity.BLOCKER
            if spec.environment == EnvironmentName.PRODUCTION
            else FindingSeverity.WARNING
        )
        findings.append(
            RuleFinding(
                rule_id="change-control-approval",
                title="Change control approval",
                passed=False,
                severity=sev,
                message=(
                    "Missing metadata tag 'change-control-approved' for governance sign-off"
                ),
                evidence_refs=["release_spec:metadata.tags"],
            )
        )

    if spec.environment == EnvironmentName.PRODUCTION and _EMERGENCY_TAG not in tags:
        missing_required = [g for g in spec.quality_gates if g.required and not g.acceptance_criteria]
        if missing_required:
            for gate in missing_required:
                findings.append(
                    RuleFinding(
                        rule_id="production-gate-policy",
                        title="Production gate policy",
                        passed=False,
                        severity=FindingSeverity.BLOCKER,
                        message=f"Production release requires documented criteria for gate '{gate.name}'",
                        evidence_refs=[f"release_spec:quality_gates:{gate.id}"],
                    )
                )
        else:
            findings.append(
                RuleFinding(
                    rule_id="production-gate-policy",
                    title="Production gate policy",
                    passed=True,
                    severity=FindingSeverity.INFO,
                    message="Production quality gates have acceptance criteria",
                    evidence_refs=["release_spec:quality_gates"],
                )
            )

    if not spec.metadata.team:
        findings.append(
            RuleFinding(
                rule_id="owning-team",
                title="Owning team",
                passed=False,
                severity=FindingSeverity.WARNING,
                message="metadata.team is not set for accountability",
                evidence_refs=["release_spec:metadata.team"],
            )
        )
    else:
        findings.append(
            RuleFinding(
                rule_id="owning-team",
                title="Owning team",
                passed=True,
                severity=FindingSeverity.INFO,
                message=f"Owning team: {spec.metadata.team}",
                evidence_refs=["release_spec:metadata.team"],
            )
        )

    optional_gates_failing_docs = [
        g for g in spec.quality_gates if not g.required and not g.acceptance_criteria
    ]
    if optional_gates_failing_docs:
        findings.append(
            RuleFinding(
                rule_id="optional-gate-policy",
                title="Optional gate documentation",
                passed=False,
                severity=FindingSeverity.INFO,
                message=(
                    f"{len(optional_gates_failing_docs)} optional gate(s) lack "
                    "acceptance criteria"
                ),
                evidence_refs=[
                    f"release_spec:quality_gates:{g.id}" for g in optional_gates_failing_docs
                ],
            )
        )

    return RuleSnapshot(agent_id=AGENT_ID, findings=findings)