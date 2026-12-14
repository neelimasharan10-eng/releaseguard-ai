"""PDF export for release assessment."""

from __future__ import annotations

from io import BytesIO

from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from releaseguard.application.orchestrator.schema import ConsolidatedReleaseReport
from releaseguard.dashboard.analysis.projections import AssessmentProjection, project_assessment
from releaseguard.dashboard.analysis.risk import RiskBreakdown, compute_risk_score
from releaseguard.infrastructure.jira.models import JiraReleaseTicket


def build_pdf_bytes(
    report: ConsolidatedReleaseReport,
    *,
    jira_issues: list[JiraReleaseTicket] | None = None,
    risk: RiskBreakdown | None = None,
    projection: AssessmentProjection | None = None,
) -> bytes:
    risk = risk or compute_risk_score(report)
    projection = projection or project_assessment(report, jira_issues)

    buf = BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=letter, title=f"ReleaseGuard {report.version}")
    styles = getSampleStyleSheet()
    story: list = []

    story.append(Paragraph("ReleaseGuard AI — Release Assessment", styles["Title"]))
    story.append(Spacer(1, 12))
    meta = [
        ["Release", report.release_id],
        ["Version", report.version],
        ["Status", report.overall_status.value],
        ["Risk score", str(risk.score)],
        ["Evaluated", report.evaluated_at.isoformat()],
    ]
    story.append(_table(meta))
    story.append(Spacer(1, 12))
    story.append(Paragraph(report.summary, styles["BodyText"]))
    story.append(Spacer(1, 16))

    story.append(Paragraph("Ticket findings", styles["Heading2"]))
    ticket_data = [["Key", "Status", "Label", "Findings"]]
    for row in projection.ticket_rows[:40]:
        ticket_data.append(
            [
                row.issue_key,
                row.status,
                row.label.value,
                "; ".join(row.findings)[:120],
            ]
        )
    story.append(_table(ticket_data))
    story.append(Spacer(1, 16))

    story.append(Paragraph("Recommended actions", styles["Heading2"]))
    for row in projection.recommended_actions[:25]:
        story.append(
            Paragraph(
                f"<b>[{row.label.value}]</b> {row.category}: {row.text}",
                styles["BodyText"],
            )
        )

    doc.build(story)
    return buf.getvalue()


def _table(rows: list[list[str]]) -> Table:
    table = Table(rows, hAlign="LEFT")
    table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#e8eef5")),
                ("GRID", (0, 0), (-1, -1), 0.25, colors.grey),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
            ]
        )
    )
    return table