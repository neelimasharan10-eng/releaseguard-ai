"""View-model projections from consolidated reports."""

from __future__ import annotations

import re
from dataclasses import dataclass, field

from releaseguard.application.orchestrator.schema import ConsolidatedReleaseReport
from releaseguard.application.rules.models import RuleFinding
from releaseguard.dashboard.analysis.labels import (
    FactInferenceLabel,
    classify_finding,
    classify_text_row,
)
from releaseguard.infrastructure.jira.models import JiraReleaseTicket

_JIRA_REF = re.compile(r"jira:([A-Z][A-Z0-9]+-\d+)", re.IGNORECASE)


@dataclass
class TicketRow:
    issue_key: str
    summary: str
    status: str
    findings: list[str] = field(default_factory=list)
    evidence_refs: list[str] = field(default_factory=list)
    label: FactInferenceLabel = FactInferenceLabel.CONFIRMED


@dataclass
class TextRow:
    category: str
    text: str
    label: FactInferenceLabel
    agent_id: str | None = None


@dataclass
class AssessmentProjection:
    ticket_rows: list[TicketRow]
    blockers: list[TextRow]
    qa_indicators: list[TextRow]
    dependency_items: list[TextRow]
    governance_gaps: list[TextRow]
    recommended_actions: list[TextRow]
    rule_findings: list[tuple[RuleFinding, FactInferenceLabel]]


def project_assessment(
    report: ConsolidatedReleaseReport,
    jira_issues: list[JiraReleaseTicket] | None = None,
) -> AssessmentProjection:
    issues = jira_issues or []
    issue_map = {i.key.upper(): i for i in issues}
    keys_from_refs = _keys_from_report(report)
    all_keys = sorted(set(issue_map.keys()) | keys_from_refs)

    ticket_rows: list[TicketRow] = []
    for key in all_keys:
        issue = issue_map.get(key)
        related = [f for f in report.findings if any(key in ref.upper() for ref in f.evidence_refs)]
        refs = _unique_refs(related)
        ticket_rows.append(
            TicketRow(
                issue_key=key,
                summary=issue.summary if issue and issue.summary else "(summary unavailable)",
                status=_status_name(issue),
                findings=[f.message for f in related],
                evidence_refs=refs,
                label=FactInferenceLabel.CONFIRMED if refs else FactInferenceLabel.AI_INFERENCE,
            )
        )

    rule_findings = [(f, classify_finding(f)) for f in report.findings]
    blockers = _blockers(report)
    qa_indicators = _qa_indicators(report)
    dependency_items = _dependencies(report)
    governance_gaps = _governance_gaps(report)
    recommended_actions = _recommended_actions(report)

    return AssessmentProjection(
        ticket_rows=ticket_rows,
        blockers=blockers,
        qa_indicators=qa_indicators,
        dependency_items=dependency_items,
        governance_gaps=governance_gaps,
        recommended_actions=recommended_actions,
        rule_findings=rule_findings,
    )


def _keys_from_report(report: ConsolidatedReleaseReport) -> set[str]:
    keys: set[str] = set()
    for ref in report.evidence_refs:
        match = _JIRA_REF.search(ref)
        if match:
            keys.add(match.group(1).upper())
    for finding in report.findings:
        for ref in finding.evidence_refs:
            match = _JIRA_REF.search(ref)
            if match:
                keys.add(match.group(1).upper())
    return keys


def _unique_refs(findings: list[RuleFinding]) -> list[str]:
    seen: set[str] = set()
    out: list[str] = []
    for f in findings:
        for ref in f.evidence_refs:
            if ref not in seen:
                seen.add(ref)
                out.append(ref)
    return out


def _status_name(issue: JiraReleaseTicket | None) -> str:
    if issue is None or issue.status is None:
        return "—"
    return issue.status.name or issue.status.category or "—"


def _blockers(report: ConsolidatedReleaseReport) -> list[TextRow]:
    decision = _agent_output(report, "release_decision")
    rows: list[TextRow] = []
    if decision:
        for msg in decision.get("blockers") or []:
            rows.append(
                TextRow(
                    category="Blocker",
                    text=msg,
                    label=FactInferenceLabel.CONFIRMED,
                    agent_id="release_decision",
                )
            )
    for finding in report.findings:
        if not finding.passed and finding.severity.value == "blocker":
            rows.append(
                TextRow(
                    category="Rule blocker",
                    text=finding.message,
                    label=classify_finding(finding),
                    agent_id=finding.rule_id,
                )
            )
    return _dedupe_text_rows(rows)


def _qa_indicators(report: ConsolidatedReleaseReport) -> list[TextRow]:
    output = _agent_output(report, "qa_readiness")
    rows: list[TextRow] = []
    if not output:
        return rows
    aligned = output.get("gates_aligned")
    if aligned is not None:
        rows.append(
            TextRow(
                category="Gates aligned",
                text=str(aligned),
                label=FactInferenceLabel.CONFIRMED,
                agent_id="qa_readiness",
            )
        )
    for signal in output.get("coverage_signals") or []:
        rows.append(
            TextRow(
                category="Coverage signal",
                text=signal,
                label=FactInferenceLabel.CONFIRMED,
                agent_id="qa_readiness",
            )
        )
    insights = output.get("llm_insights") or {}
    for risk in insights.get("key_risks") or []:
        rows.append(
            TextRow(
                category="Insight",
                text=risk,
                label=classify_text_row(from_llm_insights=True),
                agent_id="qa_readiness",
            )
        )
    return rows


def _dependencies(report: ConsolidatedReleaseReport) -> list[TextRow]:
    output = _agent_output(report, "dependency_analysis")
    rows: list[TextRow] = []
    if not output:
        return rows
    pinned = output.get("pinned_artifact_count")
    if pinned is not None:
        rows.append(
            TextRow(
                category="Pinned artifacts",
                text=str(pinned),
                label=FactInferenceLabel.CONFIRMED,
                agent_id="dependency_analysis",
            )
        )
    for name in output.get("unpinned_artifacts") or []:
        rows.append(
            TextRow(
                category="Unpinned artifact",
                text=name,
                label=FactInferenceLabel.CONFIRMED,
                agent_id="dependency_analysis",
            )
        )
    for flag in output.get("external_dependency_flags") or []:
        rows.append(
            TextRow(
                category="External dependency",
                text=flag,
                label=FactInferenceLabel.CONFIRMED,
                agent_id="dependency_analysis",
            )
        )
    insights = output.get("llm_insights") or {}
    rows.append(
        TextRow(
            category="Narrative",
            text=insights.get("narrative") or "",
            label=classify_text_row(from_llm_insights=True),
            agent_id="dependency_analysis",
        )
    )
    return [r for r in rows if r.text]


def _governance_gaps(report: ConsolidatedReleaseReport) -> list[TextRow]:
    output = _agent_output(report, "governance")
    rows: list[TextRow] = []
    if not output:
        return rows
    for violation in output.get("policy_violations") or []:
        rows.append(
            TextRow(
                category="Policy violation",
                text=violation,
                label=FactInferenceLabel.CONFIRMED,
                agent_id="governance",
            )
        )
    for finding in report.findings:
        if "governance" in finding.rule_id and not finding.passed:
            rows.append(
                TextRow(
                    category="Governance rule",
                    text=finding.message,
                    label=classify_finding(finding),
                    agent_id="governance",
                )
            )
    insights = output.get("llm_insights") or {}
    for risk in insights.get("key_risks") or []:
        rows.append(
            TextRow(
                category="Insight",
                text=risk,
                label=classify_text_row(from_llm_insights=True),
                agent_id="governance",
            )
        )
    return _dedupe_text_rows(rows)


def _recommended_actions(report: ConsolidatedReleaseReport) -> list[TextRow]:
    rows: list[TextRow] = []
    decision = _agent_output(report, "release_decision")
    if decision:
        rec = decision.get("recommendation")
        if rec:
            rows.append(
                TextRow(
                    category="Release recommendation",
                    text=str(rec).replace("_", " ").upper(),
                    label=FactInferenceLabel.CONFIRMED,
                    agent_id="release_decision",
                )
            )
        insights = decision.get("llm_insights") or {}
        for risk in insights.get("key_risks") or []:
            rows.append(
                TextRow(
                    category="Mitigate risk",
                    text=risk,
                    label=classify_text_row(from_llm_insights=True),
                    agent_id="release_decision",
                )
            )
        narrative = insights.get("narrative") or ""
        if narrative:
            rows.append(
                TextRow(
                    category="Decision narrative",
                    text=narrative,
                    label=classify_text_row(from_llm_insights=True),
                    agent_id="release_decision",
                )
            )
    for finding in report.findings:
        if not finding.passed:
            rows.append(
                TextRow(
                    category="Address finding",
                    text=f"{finding.title}: {finding.message}",
                    label=classify_finding(finding),
                    agent_id=finding.rule_id,
                )
            )
    return _dedupe_text_rows(rows)


def _agent_output(report: ConsolidatedReleaseReport, agent_id: str) -> dict | None:
    for envelope in report.agent_outputs:
        if envelope.agent_id == agent_id:
            return envelope.output
    return None


def _dedupe_text_rows(rows: list[TextRow]) -> list[TextRow]:
    seen: set[tuple[str, str]] = set()
    out: list[TextRow] = []
    for row in rows:
        key = (row.category, row.text)
        if not row.text or key in seen:
            continue
        seen.add(key)
        out.append(row)
    return out