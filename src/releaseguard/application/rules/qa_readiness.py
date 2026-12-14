"""Rules for QA readiness and gate alignment."""

from __future__ import annotations

from releaseguard.application.agents.context import JiraIssueBundle
from releaseguard.application.models import ReleaseSpecification
from releaseguard.application.rules.models import FindingSeverity, RuleFinding, RuleSnapshot

AGENT_ID = "qa_readiness"

_TEST_GATE_KEYWORDS = ("test", "qa", "smoke", "regression", "coverage")


def evaluate_qa_readiness(spec: ReleaseSpecification, jira: JiraIssueBundle) -> RuleSnapshot:
    findings: list[RuleFinding] = []

    required_gates = [g for g in spec.quality_gates if g.required]
    if not required_gates:
        findings.append(
            RuleFinding(
                rule_id="required-gates-present",
                title="Required quality gates",
                passed=False,
                severity=FindingSeverity.BLOCKER,
                message="No required quality gates defined",
                evidence_refs=["release_spec:quality_gates"],
            )
        )
    else:
        findings.append(
            RuleFinding(
                rule_id="required-gates-present",
                title="Required quality gates",
                passed=True,
                severity=FindingSeverity.INFO,
                message=f"{len(required_gates)} required gate(s) defined",
                evidence_refs=["release_spec:quality_gates"],
            )
        )

    test_gates = [
        g
        for g in spec.quality_gates
        if any(kw in g.id.lower() or kw in g.name.lower() for kw in _TEST_GATE_KEYWORDS)
    ]
    if test_gates:
        empty_test_gates = [g for g in test_gates if not g.acceptance_criteria]
        if empty_test_gates:
            for gate in empty_test_gates:
                findings.append(
                    RuleFinding(
                        rule_id="test-gate-criteria",
                        title="Test gate criteria",
                        passed=False,
                        severity=FindingSeverity.BLOCKER,
                        message=f"Test-related gate '{gate.name}' lacks acceptance criteria",
                        evidence_refs=[f"release_spec:quality_gates:{gate.id}"],
                    )
                )
        else:
            findings.append(
                RuleFinding(
                    rule_id="test-gate-criteria",
                    title="Test gate criteria",
                    passed=True,
                    severity=FindingSeverity.INFO,
                    message=f"{len(test_gates)} test-related gate(s) have criteria",
                    evidence_refs=["release_spec:quality_gates"],
                )
            )

    open_qa_issues = _open_issues_matching(jira, keywords=_TEST_GATE_KEYWORDS)
    if jira.issues and open_qa_issues:
        for issue in open_qa_issues:
            status_name = issue.status.name if issue.status else "unknown"
            findings.append(
                RuleFinding(
                    rule_id="jira-qa-work-open",
                    title="Open QA Jira work",
                    passed=False,
                    severity=FindingSeverity.WARNING,
                    message=f"Jira {issue.key} still open ({status_name})",
                    evidence_refs=[f"jira:{issue.key}:status"],
                )
            )
    elif jira.issues:
        findings.append(
            RuleFinding(
                rule_id="jira-qa-work-open",
                title="Open QA Jira work",
                passed=True,
                severity=FindingSeverity.INFO,
                message="No open QA/test-tagged Jira issues in bundle",
                evidence_refs=["jira:bundle"],
            )
        )

    return RuleSnapshot(agent_id=AGENT_ID, findings=findings)


def _open_issues_matching(jira: JiraIssueBundle, *, keywords: tuple[str, ...]) -> list:
    open_issues = []
    for issue in jira.issues:
        category = (issue.status.category or "").lower() if issue.status else ""
        if category == "done":
            continue
        text = " ".join(
            filter(
                None,
                [issue.key, issue.summary or "", issue.description_plain or ""],
            )
        ).lower()
        if any(kw in text for kw in keywords):
            open_issues.append(issue)
    return open_issues