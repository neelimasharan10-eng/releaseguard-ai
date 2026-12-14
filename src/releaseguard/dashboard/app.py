"""Streamlit entrypoint for ReleaseGuard AI release readiness dashboard."""

from __future__ import annotations

import asyncio
from datetime import UTC, datetime

import streamlit as st

from releaseguard.dashboard.analysis.projections import project_assessment
from releaseguard.dashboard.analysis.risk import compute_risk_score
from releaseguard.dashboard.components.legend import render_legend
from releaseguard.dashboard.components.sections import (
    render_blockers,
    render_dependencies,
    render_governance_gaps,
    render_qa_completion,
    render_recommended_actions,
    render_release_status,
    render_rule_findings_table,
    render_ticket_findings,
)
from releaseguard.dashboard.reporting.excel import build_excel_workbook_bytes
from releaseguard.dashboard.reporting.pdf import build_pdf_bytes
from releaseguard.dashboard.service import AssessmentResult, run_read_only_assessment
from releaseguard.infrastructure.config import get_settings


def _run_async(coro):
    return asyncio.run(coro)


def main() -> None:
    st.set_page_config(
        page_title="ReleaseGuard AI",
        page_icon="🛡️",
        layout="wide",
    )
    st.title("ReleaseGuard AI")
    st.caption("Read-only QA release readiness assessment")

    settings = get_settings()
    render_legend()

    with st.sidebar:
        st.header("Release scope")
        fix_version = st.text_input("Jira fix version", placeholder="e.g. 2025.12.0")
        project_key = st.text_input("Project key (optional)", placeholder="e.g. PROJ")
        run_clicked = st.button(
            "Run read-only assessment",
            type="primary",
            use_container_width=True,
        )
        st.divider()
        st.markdown("**Jira**")
        if settings.jira_configured:
            st.success("Jira configured — issues fetched via read-only JQL.")
        else:
            st.warning("Demo mode: Jira not configured; sample issues used.")

    if run_clicked:
        if not fix_version.strip():
            st.error("Enter a Jira release / fix version.")
        else:
            with st.spinner("Running orchestrator…"):
                try:
                    result = _run_async(
                        run_read_only_assessment(
                            fix_version,
                            project_key or None,
                            settings=settings,
                        )
                    )
                    st.session_state["assessment"] = result
                except Exception as exc:  # noqa: BLE001 — surface to QA lead in UI
                    st.error(f"Assessment failed: {exc}")

    result: AssessmentResult | None = st.session_state.get("assessment")
    if result is None:
        st.info("Enter a fix version and run a read-only assessment to see results.")
        return

    if result.demo_mode:
        st.info(
            "**Demo mode** — configure `RELEASEGUARD_JIRA_*` for live Jira. "
            f"Would have used JQL: `{result.jql}`"
        )
    else:
        st.success(f"Loaded **{len(result.jira_issues)}** issue(s) via JQL: `{result.jql}`")

    report = result.report
    projection = project_assessment(report, result.jira_issues)
    risk = compute_risk_score(report)

    render_release_status(report, risk)
    st.divider()
    render_ticket_findings(projection)
    col_a, col_b = st.columns(2)
    with col_a:
        render_blockers(projection)
        render_qa_completion(projection)
    with col_b:
        render_dependencies(projection)
        render_governance_gaps(projection)
    render_recommended_actions(projection)
    render_rule_findings_table(projection)

    stamp = datetime.now(UTC).strftime("%Y%m%d-%H%M")
    slug = result.fix_version.replace(" ", "-")
    xlsx = build_excel_workbook_bytes(
        report, jira_issues=result.jira_issues, risk=risk, projection=projection
    )
    pdf = build_pdf_bytes(report, jira_issues=result.jira_issues, risk=risk, projection=projection)
    st.download_button(
        "Download Excel report",
        data=xlsx,
        file_name=f"releaseguard-{slug}-{stamp}.xlsx",
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    )
    st.download_button(
        "Download PDF report",
        data=pdf,
        file_name=f"releaseguard-{slug}-{stamp}.pdf",
        mime="application/pdf",
    )


main()