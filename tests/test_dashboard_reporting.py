import pytest

from releaseguard.application.orchestrator.orchestrator import ReleaseReadinessOrchestrator
from releaseguard.dashboard.analysis.projections import project_assessment
from releaseguard.dashboard.analysis.risk import compute_risk_score
from releaseguard.dashboard.reporting.excel import build_excel_workbook_bytes
from releaseguard.dashboard.reporting.pdf import build_pdf_bytes
from releaseguard.infrastructure.llm.stub import StubLlmAnalyzer
from tests.test_agents_orchestrator import _demo_spec


@pytest.mark.asyncio
async def test_excel_export_non_empty() -> None:
    report = await ReleaseReadinessOrchestrator(llm_analyzer=StubLlmAnalyzer()).orchestrate(
        _demo_spec(),
    )
    projection = project_assessment(report, [])
    risk = compute_risk_score(report)
    data = build_excel_workbook_bytes(report, projection=projection, risk=risk)
    assert data[:2] == b"PK"
    assert len(data) > 500


@pytest.mark.asyncio
async def test_pdf_export_non_empty() -> None:
    report = await ReleaseReadinessOrchestrator(llm_analyzer=StubLlmAnalyzer()).orchestrate(
        _demo_spec(),
    )
    projection = project_assessment(report, [])
    data = build_pdf_bytes(report, projection=projection, risk=compute_risk_score(report))
    assert data.startswith(b"%PDF")
    assert len(data) > 200


@pytest.mark.asyncio
async def test_exports_include_label_columns() -> None:
    from io import BytesIO

    from openpyxl import load_workbook

    report = await ReleaseReadinessOrchestrator(llm_analyzer=StubLlmAnalyzer()).orchestrate(
        _demo_spec(),
    )
    wb_bytes = build_excel_workbook_bytes(report)
    wb = load_workbook(BytesIO(wb_bytes))
    ws = wb["Findings"]
    headers = [cell.value for cell in ws[1]]
    assert "Label" in headers