"""Unit tests for defect_risk deterministic rules."""

from releaseguard.application.agents.context import JiraIssueBundle
from releaseguard.application.rules import defect_risk as rules
from releaseguard.infrastructure.jira.models import JiraIssueStatus, JiraNamedField, JiraReleaseTicket
from tests.fixtures.jira_issues import open_high_bug


def test_qa_regression_checklist_is_not_classified_as_defect() -> None:
    issue = JiraReleaseTicket(
        key="REL-401",
        summary="QA regression checklist for release 2.0",
        status=JiraIssueStatus(name="In Progress", category="In Progress"),
        priority=JiraNamedField(name="Medium"),
    )
    snap = rules.evaluate_defect_risk(JiraIssueBundle(issues=[issue]))
    open_rule = next(f for f in snap.findings if f.rule_id == "open-defect-count")
    assert open_rule.passed is True


def test_regression_bug_still_classified_as_defect() -> None:
    snap = rules.evaluate_defect_risk(JiraIssueBundle(issues=[open_high_bug()]))
    open_rule = next(f for f in snap.findings if f.rule_id == "open-defect-count")
    assert open_rule.passed is False