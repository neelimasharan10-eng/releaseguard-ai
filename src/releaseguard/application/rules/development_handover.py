"""Rules for development handover completeness."""

from __future__ import annotations

from releaseguard.application.models import ReleaseSpecification
from releaseguard.application.rules.models import FindingSeverity, RuleFinding, RuleSnapshot

AGENT_ID = "development_handover"

_RUNBOOK_TAG_PREFIX = "runbook:"


def evaluate_development_handover(spec: ReleaseSpecification) -> RuleSnapshot:
    findings: list[RuleFinding] = []

    if not spec.artifacts:
        findings.append(
            RuleFinding(
                rule_id="artifacts-declared",
                title="Deployable artifacts",
                passed=False,
                severity=FindingSeverity.BLOCKER,
                message="No artifacts declared for deployment",
                evidence_refs=["release_spec:artifacts"],
            )
        )
    else:
        findings.append(
            RuleFinding(
                rule_id="artifacts-declared",
                title="Deployable artifacts",
                passed=True,
                severity=FindingSeverity.INFO,
                message=f"{len(spec.artifacts)} artifact(s) declared",
                evidence_refs=["release_spec:artifacts"],
            )
        )
        for idx, artifact in enumerate(spec.artifacts):
            if not artifact.version or not str(artifact.version).strip():
                findings.append(
                    RuleFinding(
                        rule_id="artifact-version-pinned",
                        title="Artifact version pin",
                        passed=False,
                        severity=FindingSeverity.WARNING,
                        message=f"Artifact '{artifact.name}' has no version pin",
                        evidence_refs=[f"release_spec:artifacts[{idx}].version"],
                    )
                )

    owner = spec.metadata.owner
    if not owner or not str(owner).strip():
        findings.append(
            RuleFinding(
                rule_id="release-owner",
                title="Release owner",
                passed=False,
                severity=FindingSeverity.WARNING,
                message="Release metadata.owner is not set",
                evidence_refs=["release_spec:metadata.owner"],
            )
        )
    else:
        findings.append(
            RuleFinding(
                rule_id="release-owner",
                title="Release owner",
                passed=True,
                severity=FindingSeverity.INFO,
                message=f"Release owner: {owner}",
                evidence_refs=["release_spec:metadata.owner"],
            )
        )

    runbook_tags = [t for t in spec.metadata.tags if t.startswith(_RUNBOOK_TAG_PREFIX)]
    if not runbook_tags:
        findings.append(
            RuleFinding(
                rule_id="deploy-runbook-tag",
                title="Deploy runbook reference",
                passed=False,
                severity=FindingSeverity.WARNING,
                message=(
                    "No runbook tag found (expected metadata.tags entry like "
                    "'runbook:<doc-id>')"
                ),
                evidence_refs=["release_spec:metadata.tags"],
            )
        )
    else:
        findings.append(
            RuleFinding(
                rule_id="deploy-runbook-tag",
                title="Deploy runbook reference",
                passed=True,
                severity=FindingSeverity.INFO,
                message=f"Runbook tag(s): {', '.join(runbook_tags)}",
                evidence_refs=["release_spec:metadata.tags"],
            )
        )

    gates_without_criteria = [
        g for g in spec.quality_gates if not g.acceptance_criteria
    ]
    if gates_without_criteria:
        for gate in gates_without_criteria:
            findings.append(
                RuleFinding(
                    rule_id="gate-documentation",
                    title="Quality gate documentation",
                    passed=False,
                    severity=FindingSeverity.WARNING,
                    message=f"Gate '{gate.name}' has no acceptance_criteria documented",
                    evidence_refs=[f"release_spec:quality_gates:{gate.id}"],
                )
            )
    else:
        findings.append(
            RuleFinding(
                rule_id="gate-documentation",
                title="Quality gate documentation",
                passed=True,
                severity=FindingSeverity.INFO,
                message="All quality gates have acceptance criteria documented",
                evidence_refs=["release_spec:quality_gates"],
            )
        )

    return RuleSnapshot(agent_id=AGENT_ID, findings=findings)