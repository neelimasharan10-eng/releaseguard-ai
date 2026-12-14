"""Rules for artifact pins and external dependency signals."""

from __future__ import annotations

from releaseguard.application.models import ReleaseSpecification
from releaseguard.application.rules.models import FindingSeverity, RuleFinding, RuleSnapshot

AGENT_ID = "dependency_analysis"


def evaluate_dependency_analysis(spec: ReleaseSpecification) -> RuleSnapshot:
    findings: list[RuleFinding] = []

    if not spec.artifacts:
        findings.append(
            RuleFinding(
                rule_id="dependency-artifacts",
                title="Release artifacts",
                passed=False,
                severity=FindingSeverity.BLOCKER,
                message="No artifacts to analyze for dependency pins",
                evidence_refs=["release_spec:artifacts"],
            )
        )
        return RuleSnapshot(agent_id=AGENT_ID, findings=findings)

    unpinned: list[str] = []
    for idx, artifact in enumerate(spec.artifacts):
        if not artifact.version or not str(artifact.version).strip():
            unpinned.append(artifact.name)
            findings.append(
                RuleFinding(
                    rule_id="version-pin",
                    title="Version pin",
                    passed=False,
                    severity=FindingSeverity.BLOCKER,
                    message=f"Artifact '{artifact.name}' is not version-pinned",
                    evidence_refs=[f"release_spec:artifacts[{idx}].version"],
                )
            )

    pinned_count = len(spec.artifacts) - len(unpinned)
    if pinned_count:
        findings.append(
            RuleFinding(
                rule_id="pinned-artifacts-summary",
                title="Pinned artifacts",
                passed=True,
                severity=FindingSeverity.INFO,
                message=f"{pinned_count} artifact(s) have explicit version pins",
                evidence_refs=["release_spec:artifacts"],
            )
        )

    external_tags = [t for t in spec.metadata.tags if t.startswith("external-dep:")]
    if external_tags:
        findings.append(
            RuleFinding(
                rule_id="external-dependency-tags",
                title="External dependency declarations",
                passed=True,
                severity=FindingSeverity.INFO,
                message=f"External dependency tag(s): {', '.join(external_tags)}",
                evidence_refs=["release_spec:metadata.tags"],
            )
        )
    else:
        findings.append(
            RuleFinding(
                rule_id="external-dependency-tags",
                title="External dependency declarations",
                passed=False,
                severity=FindingSeverity.WARNING,
                message="No external-dep:* tags in metadata (declare third-party deps)",
                evidence_refs=["release_spec:metadata.tags"],
            )
        )

    mismatched = [
        a
        for a in spec.artifacts
        if a.version and spec.version and a.version != spec.version
    ]
    if mismatched:
        for art in mismatched:
            findings.append(
                RuleFinding(
                    rule_id="release-version-alignment",
                    title="Release version alignment",
                    passed=False,
                    severity=FindingSeverity.WARNING,
                    message=(
                        f"Artifact '{art.name}' version '{art.version}' "
                        f"differs from release version '{spec.version}'"
                    ),
                    evidence_refs=[
                        f"release_spec:artifacts:{art.name}.version",
                        "release_spec:version",
                    ],
                )
            )

    return RuleSnapshot(agent_id=AGENT_ID, findings=findings)