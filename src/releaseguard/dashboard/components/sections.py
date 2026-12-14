"""Reusable dashboard sections backed by assessment projections."""

from __future__ import annotations

import streamlit as st

from releaseguard.application.orchestrator.schema import ConsolidatedReleaseReport
from releaseguard.dashboard.analysis.labels import FactInferenceLabel
from releaseguard.dashboard.analysis.projections import AssessmentProjection
from releaseguard.dashboard.analysis.risk import (
    RISK_FORMULA_RULES,
    RiskBreakdown,
    compute_risk_score,
)
from releaseguard.dashboard.components.styles import badge_html, inject_badge_styles


def render_release_status(
    report: ConsolidatedReleaseReport,
    risk: RiskBreakdown | None = None,
) -> None:
    risk = risk or compute_risk_score(report)
    st.subheader("Release status & risk")
    c1, c2, c3 = st.columns(3)
    c1.metric("Overall status", report.overall_status.value.replace("_", " ").title())
    c2.metric("Risk score", risk.score, help="0 = low risk, 100 = high risk")
    c3.metric("Evaluated", report.evaluated_at.strftime("%Y-%m-%d %H:%M UTC"))
    st.caption(report.summary)
    with st.expander("Risk score formula & rules"):
        for line in RISK_FORMULA_RULES:
            st.markdown(f"- {line}")
        st.json(
            {
                "base_from_status": risk.base_from_status,
                "blocker_penalty": risk.blocker_penalty,
                "warning_penalty": risk.warning_penalty,
                "defect_penalty": risk.defect_penalty,
                "governance_penalty": risk.governance_penalty,
                "final_score": risk.score,
            }
        )


def render_ticket_findings(projection: AssessmentProjection) -> None:
    st.subheader("Ticket-level findings")
    inject_badge_styles()
    if not projection.ticket_rows:
        st.info("No Jira tickets linked to this assessment.")
        return
    rows = []
    for t in projection.ticket_rows:
        rows.append(
            {
                "Key": t.issue_key,
                "Summary": t.summary,
                "Status": t.status,
                "Findings": "; ".join(t.findings) if t.findings else "—",
                "Evidence": "; ".join(t.evidence_refs) if t.evidence_refs else "—",
                "Label": t.label.value,
            }
        )
    st.dataframe(rows, use_container_width=True, hide_index=True)


def _render_text_list(title: str, items: list, *, empty: str) -> None:
    st.subheader(title)
    inject_badge_styles()
    if not items:
        st.write(empty)
        return
    for item in items:
        label: FactInferenceLabel = item.label
        st.markdown(
            f"{badge_html(label)} **{item.category}** — {item.text}",
            unsafe_allow_html=True,
        )


def render_blockers(projection: AssessmentProjection) -> None:
    _render_text_list("Blockers", projection.blockers, empty="No blockers reported.")


def render_qa_completion(projection: AssessmentProjection) -> None:
    _render_text_list(
        "QA completion indicators",
        projection.qa_indicators,
        empty="No QA readiness signals in this run.",
    )


def render_dependencies(projection: AssessmentProjection) -> None:
    _render_text_list(
        "Dependencies summary",
        projection.dependency_items,
        empty="No dependency analysis output.",
    )


def render_governance_gaps(projection: AssessmentProjection) -> None:
    _render_text_list(
        "Governance gaps",
        projection.governance_gaps,
        empty="No governance gaps detected.",
    )


def render_recommended_actions(projection: AssessmentProjection) -> None:
    _render_text_list(
        "Recommended actions",
        projection.recommended_actions,
        empty="No actions suggested.",
    )


def render_rule_findings_table(projection: AssessmentProjection) -> None:
    st.subheader("All rule findings")
    rows = []
    for finding, label in projection.rule_findings:
        rows.append(
            {
                "Rule": finding.rule_id,
                "Title": finding.title,
                "Passed": finding.passed,
                "Severity": finding.severity.value,
                "Message": finding.message,
                "Label": label.value,
                "Evidence": "; ".join(finding.evidence_refs),
            }
        )
    st.dataframe(rows, use_container_width=True, hide_index=True)