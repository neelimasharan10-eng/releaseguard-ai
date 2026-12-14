"""Rules for defect severity and trend from Jira-like tickets."""

from __future__ import annotations

from releaseguard.application.agents.context import JiraIssueBundle
from releaseguard.application.rules.models import FindingSeverity, RuleFinding, RuleSnapshot

AGENT_ID = "defect_risk"

_HIGH_PRIORITY_NAMES = frozenset({"highest", "high", "critical", "blocker"})
_DEFECT_KEYWORDS = ("bug", "defect", "regression", "incident")


def evaluate_defect_risk(jira: JiraIssueBundle) -> RuleSnapshot:
    findings: list[RuleFinding] = []

    defects = [_is_defect(issue) for issue in jira.issues]
    defect_issues = [issue for is_def, issue in zip(defects, jira.issues, strict=True) if is_def]

    open_defects = [i for i in defect_issues if not _is_done(i)]
    high_open = [i for i in open_defects if _is_high_priority(i)]

    findings.append(
        RuleFinding(
            rule_id="open-defect-count",
            title="Open defects",
            passed=len(open_defects) == 0,
            severity=FindingSeverity.BLOCKER if open_defects else FindingSeverity.INFO,
            message=(
                f"{len(open_defects)} open defect(s) in Jira bundle"
                if open_defects
                else "No open defects in Jira bundle"
            ),
            evidence_refs=[f"jira:{i.key}:status" for i in open_defects] or ["jira:bundle"],
        )
    )

    if high_open:
        findings.append(
            RuleFinding(
                rule_id="high-severity-defects",
                title="High-severity open defects",
                passed=False,
                severity=FindingSeverity.BLOCKER,
                message=f"{len(high_open)} high/critical open defect(s)",
                evidence_refs=[
                    f"jira:{i.key}:priority" for i in high_open
                ],
            )
        )
    elif jira.issues:
        findings.append(
            RuleFinding(
                rule_id="high-severity-defects",
                title="High-severity open defects",
                passed=True,
                severity=FindingSeverity.INFO,
                message="No high-severity open defects",
                evidence_refs=["jira:bundle"],
            )
        )

    worsening = [i for i in open_defects if _recently_escalated(i)]
    if worsening:
        findings.append(
            RuleFinding(
                rule_id="defect-trend",
                title="Defect priority trend",
                passed=False,
                severity=FindingSeverity.WARNING,
                message=f"{len(worsening)} defect(s) show recent priority escalation",
                evidence_refs=[f"jira:{i.key}:changelog" for i in worsening],
            )
        )
    elif defect_issues:
        findings.append(
            RuleFinding(
                rule_id="defect-trend",
                title="Defect priority trend",
                passed=True,
                severity=FindingSeverity.INFO,
                message="No recent priority escalations on open defects",
                evidence_refs=["jira:bundle"],
            )
        )

    return RuleSnapshot(agent_id=AGENT_ID, findings=findings)


def _is_defect(issue) -> bool:
    text = " ".join(
        filter(None, [issue.key, issue.summary or "", issue.description_plain or ""])
    ).lower()
    return any(kw in text for kw in _DEFECT_KEYWORDS)


def _is_done(issue) -> bool:
    if issue.status and issue.status.category:
        return issue.status.category.lower() == "done"
    if issue.status and issue.status.name:
        return issue.status.name.lower() in {"done", "closed", "resolved"}
    return False


def _is_high_priority(issue) -> bool:
    name = (issue.priority.name or "").lower() if issue.priority else ""
    return name in _HIGH_PRIORITY_NAMES


def _recently_escalated(issue) -> bool:
    for entry in issue.changelog:
        for item in entry.items:
            if (item.field or "").lower() == "priority":
                to_val = (item.to_string or "").lower()
                if to_val in _HIGH_PRIORITY_NAMES:
                    return True
    return False