"""Excel export for release assessment."""

from __future__ import annotations

from io import BytesIO

from openpyxl import Workbook
from openpyxl.styles import Font

from releaseguard.application.orchestrator.schema import ConsolidatedReleaseReport
from releaseguard.dashboard.analysis.projections import AssessmentProjection, project_assessment
from releaseguard.dashboard.analysis.risk import RiskBreakdown, compute_risk_score
from releaseguard.infrastructure.jira.models import JiraReleaseTicket

_HEADER_FONT = Font(bold=True)


def build_excel_workbook_bytes(
    report: ConsolidatedReleaseReport,
    *,
    jira_issues: list[JiraReleaseTicket] | None = None,
    risk: RiskBreakdown | None = None,
    projection: AssessmentProjection | None = None,
) -> bytes:
    risk = risk or compute_risk_score(report)
    projection = projection or project_assessment(report, jira_issues)

    wb = Workbook()
    summary = wb.active
    summary.title = "Summary"
    summary.append(["Field", "Value"])
    summary.append(["Release ID", report.release_id])
    summary.append(["Version", report.version])
    summary.append(["Overall status", report.overall_status.value])
    summary.append(["Risk score", risk.score])
    summary.append(["Evaluated at", report.evaluated_at.isoformat()])
    summary.append(["Summary", report.summary])
    for cell in summary["A1:B1"][0]:
        cell.font = _HEADER_FONT

    _sheet_findings(wb, projection)
    _sheet_tickets(wb, projection)
    _sheet_actions(wb, projection)

    buf = BytesIO()
    wb.save(buf)
    return buf.getvalue()


def _sheet_findings(wb: Workbook, projection: AssessmentProjection) -> None:
    ws = wb.create_sheet("Findings")
    ws.append(["Rule ID", "Title", "Passed", "Severity", "Message", "Label", "Evidence"])
    for cell in ws[1]:
        cell.font = _HEADER_FONT
    for finding, label in projection.rule_findings:
        ws.append(
            [
                finding.rule_id,
                finding.title,
                finding.passed,
                finding.severity.value,
                finding.message,
                label.value,
                "; ".join(finding.evidence_refs),
            ]
        )


def _sheet_tickets(wb: Workbook, projection: AssessmentProjection) -> None:
    ws = wb.create_sheet("Tickets")
    ws.append(["Key", "Summary", "Status", "Label", "Findings", "Evidence"])
    for cell in ws[1]:
        cell.font = _HEADER_FONT
    for row in projection.ticket_rows:
        ws.append(
            [
                row.issue_key,
                row.summary,
                row.status,
                row.label.value,
                "; ".join(row.findings),
                "; ".join(row.evidence_refs),
            ]
        )


def _sheet_actions(wb: Workbook, projection: AssessmentProjection) -> None:
    ws = wb.create_sheet("Actions")
    ws.append(["Category", "Text", "Label", "Agent"])
    for cell in ws[1]:
        cell.font = _HEADER_FONT
    for row in projection.recommended_actions:
        ws.append([row.category, row.text, row.label.value, row.agent_id or ""])