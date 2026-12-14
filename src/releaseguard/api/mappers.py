"""Map domain entities to API response models."""

from releaseguard.application.models import (
    AgentOutputEnvelopeResponse,
    ConsolidatedReleaseReportResponse,
    JiraAttachmentResponse,
    JiraChangelogEntryResponse,
    JiraChangelogItemResponse,
    JiraCommentResponse,
    JiraIssueLinkResponse,
    JiraIssueStatusResponse,
    JiraNamedFieldResponse,
    JiraReleaseTicketResponse,
    JiraSearchIssuesResponse,
    JiraUserResponse,
    ReadinessCheckResponse,
    ReadinessReportResponse,
    RuleFindingResponse,
)
from releaseguard.application.orchestrator.schema import ConsolidatedReleaseReport
from releaseguard.domain.entities import ReleaseReadinessReport
from releaseguard.infrastructure.jira.models import JiraReleaseTicket


def to_consolidated_response(report: ConsolidatedReleaseReport) -> ConsolidatedReleaseReportResponse:
    return ConsolidatedReleaseReportResponse(
        release_id=report.release_id,
        version=report.version,
        overall_status=report.overall_status.value,
        evaluated_at=report.evaluated_at,
        summary=report.summary,
        findings=[
            RuleFindingResponse(
                rule_id=f.rule_id,
                title=f.title,
                passed=f.passed,
                severity=f.severity.value,
                message=f.message,
                evidence_refs=list(f.evidence_refs),
            )
            for f in report.findings
        ],
        evidence_refs=list(report.evidence_refs),
        agent_outputs=[
            AgentOutputEnvelopeResponse(agent_id=o.agent_id, output=o.output)
            for o in report.agent_outputs
        ],
    )


def to_readiness_response(report: ReleaseReadinessReport) -> ReadinessReportResponse:
    return ReadinessReportResponse(
        release_id=report.release_id,
        version=report.version,
        status=report.status.value,
        evaluated_at=report.evaluated_at,
        summary=report.summary,
        checks=[
            ReadinessCheckResponse(
                gate_id=c.gate_id,
                passed=c.passed,
                message=c.message,
                severity=c.severity.value,
            )
            for c in report.check_results
        ],
    )


def _to_user(user) -> JiraUserResponse | None:
    if user is None:
        return None
    return JiraUserResponse(
        account_id=user.account_id,
        display_name=user.display_name,
        email_address=user.email_address,
    )


def to_jira_ticket_response(ticket: JiraReleaseTicket) -> JiraReleaseTicketResponse:
    status = None
    if ticket.status is not None:
        status = JiraIssueStatusResponse(
            id=ticket.status.id,
            name=ticket.status.name,
            category=ticket.status.category,
        )
    priority = None
    if ticket.priority is not None:
        priority = JiraNamedFieldResponse(id=ticket.priority.id, name=ticket.priority.name)

    return JiraReleaseTicketResponse(
        key=ticket.key,
        id=ticket.id,
        summary=ticket.summary,
        description_plain=ticket.description_plain,
        status=status,
        priority=priority,
        assignee=_to_user(ticket.assignee),
        acceptance_criteria_plain=ticket.acceptance_criteria_plain,
        comments=[
            JiraCommentResponse(
                id=c.id,
                author=_to_user(c.author),
                body_plain=c.body_plain,
                created=c.created,
                updated=c.updated,
            )
            for c in ticket.comments
        ],
        issue_links=[
            JiraIssueLinkResponse(
                id=link.id,
                link_type=link.link_type,
                inward_issue_key=link.inward_issue_key,
                outward_issue_key=link.outward_issue_key,
            )
            for link in ticket.issue_links
        ],
        changelog=[
            JiraChangelogEntryResponse(
                id=entry.id,
                author=_to_user(entry.author),
                created=entry.created,
                items=[
                    JiraChangelogItemResponse(
                        field=item.field,
                        field_type=item.field_type,
                        from_string=item.from_string,
                        to_string=item.to_string,
                    )
                    for item in entry.items
                ],
            )
            for entry in ticket.changelog
        ],
        attachments=[
            JiraAttachmentResponse(
                id=att.id,
                filename=att.filename,
                mime_type=att.mime_type,
                size=att.size,
                content_url=att.content_url,
                created=att.created,
                author=_to_user(att.author),
            )
            for att in ticket.attachments
        ],
    )


def to_jira_search_response(tickets: list[JiraReleaseTicket]) -> JiraSearchIssuesResponse:
    mapped = [to_jira_ticket_response(t) for t in tickets]
    return JiraSearchIssuesResponse(issues=mapped, count=len(mapped))