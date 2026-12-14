"""Sample Jira issues for dashboard demo mode (no live Jira)."""

from releaseguard.infrastructure.jira.models import (
    JiraChangelogEntry,
    JiraChangelogItem,
    JiraIssueStatus,
    JiraNamedField,
    JiraReleaseTicket,
)


def demo_open_high_bug() -> JiraReleaseTicket:
    return JiraReleaseTicket(
        key="PROJ-123",
        summary="Regression bug in checkout",
        status=JiraIssueStatus(name="In Progress", category="In Progress"),
        priority=JiraNamedField(name="High"),
        changelog=[
            JiraChangelogEntry(
                items=[
                    JiraChangelogItem(field="priority", from_string="Medium", to_string="High")
                ]
            )
        ],
    )


def demo_done_test_task() -> JiraReleaseTicket:
    return JiraReleaseTicket(
        key="PROJ-200",
        summary="QA smoke test execution",
        status=JiraIssueStatus(name="Done", category="Done"),
    )