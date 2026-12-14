"""Runs specialised agents and merges evidence-backed findings."""

from __future__ import annotations

import asyncio
from datetime import UTC, datetime

from pydantic import BaseModel

from releaseguard.application.agents.context import AgentRunContext, JiraIssueBundle
from releaseguard.application.agents.defect_risk.runner import build_defect_risk_agent
from releaseguard.application.agents.dependency_analysis.runner import (
    build_dependency_analysis_agent,
)
from releaseguard.application.agents.development_handover.runner import (
    build_development_handover_agent,
)
from releaseguard.application.agents.governance.runner import build_governance_agent
from releaseguard.application.agents.qa_readiness.runner import build_qa_readiness_agent
from releaseguard.application.agents.release_decision.runner import build_release_decision_agent
from releaseguard.application.agents.release_decision.schema import ReleaseRecommendation
from releaseguard.application.models import ReleaseSpecification
from releaseguard.application.orchestrator.schema import (
    AgentOutputEnvelope,
    ConsolidatedReleaseReport,
)
from releaseguard.application.rules.models import FindingSeverity, RuleFinding
from releaseguard.domain.entities import ReadinessStatus
from releaseguard.domain.ports import LlmAnalyzer, ReleaseOrchestrator, SpecialisedAgent
from releaseguard.infrastructure.jira.models import JiraReleaseTicket


class ReleaseReadinessOrchestrator(ReleaseOrchestrator):
    def __init__(
        self,
        *,
        llm_analyzer: LlmAnalyzer,
        agents: list[SpecialisedAgent] | None = None,
        decision_agent: SpecialisedAgent | None = None,
    ) -> None:
        self._llm = llm_analyzer
        self._parallel_agents = agents or [
            build_development_handover_agent(llm_analyzer),
            build_qa_readiness_agent(llm_analyzer),
            build_defect_risk_agent(llm_analyzer),
            build_dependency_analysis_agent(llm_analyzer),
            build_governance_agent(llm_analyzer),
        ]
        self._decision_agent = decision_agent or build_release_decision_agent(llm_analyzer)

    async def orchestrate(
        self,
        spec: ReleaseSpecification,
        *,
        jira_issues: list[JiraReleaseTicket] | None = None,
    ) -> ConsolidatedReleaseReport:
        context = AgentRunContext(
            spec=spec,
            jira=JiraIssueBundle(issues=jira_issues or []),
        )

        parallel_outputs = await asyncio.gather(
            *[agent.run(context) for agent in self._parallel_agents]
        )

        prior: dict[str, BaseModel] = {}
        envelopes: list[AgentOutputEnvelope] = []
        for agent, output in zip(self._parallel_agents, parallel_outputs, strict=True):
            prior[agent.agent_id] = output
            envelopes.append(
                AgentOutputEnvelope(
                    agent_id=agent.agent_id,
                    output=output.model_dump(mode="json"),
                )
            )

        decision_context = context.model_copy(update={"prior_agent_outputs": prior})
        decision_output = await self._decision_agent.run(decision_context)
        envelopes.append(
            AgentOutputEnvelope(
                agent_id=self._decision_agent.agent_id,
                output=decision_output.model_dump(mode="json"),
            )
        )

        all_findings = _merge_findings((*parallel_outputs, decision_output))
        evidence_refs = _unique_evidence_refs(all_findings)
        overall = _overall_status(decision_output)
        summary = _build_summary(decision_output, overall)

        return ConsolidatedReleaseReport(
            release_id=spec.release_id,
            version=spec.version,
            overall_status=overall,
            evaluated_at=datetime.now(UTC),
            findings=all_findings,
            evidence_refs=evidence_refs,
            agent_outputs=envelopes,
            summary=summary,
        )


def _merge_findings(outputs: tuple[BaseModel, ...]) -> list[RuleFinding]:
    merged: list[RuleFinding] = []
    for output in outputs:
        snap = getattr(output, "rule_snapshot", None)
        if snap is not None:
            merged.extend(snap.findings)
    return merged


def _unique_evidence_refs(findings: list[RuleFinding]) -> list[str]:
    seen: set[str] = set()
    refs: list[str] = []
    for finding in findings:
        for ref in finding.evidence_refs:
            if ref not in seen:
                seen.add(ref)
                refs.append(ref)
    return refs


def _overall_status(decision_output: BaseModel) -> ReadinessStatus:
    recommendation = getattr(decision_output, "recommendation", None)
    if recommendation == ReleaseRecommendation.GO:
        return ReadinessStatus.READY
    if recommendation == ReleaseRecommendation.CONDITIONAL:
        return ReadinessStatus.AT_RISK
    return ReadinessStatus.NOT_READY


def _build_summary(decision_output: BaseModel, status: ReadinessStatus) -> str:
    recommendation = getattr(decision_output, "recommendation", None)
    blockers = getattr(decision_output, "blockers", []) or []
    if blockers:
        return (
            f"Release {status.value}: {recommendation} with "
            f"{len(blockers)} blocker(s) from specialised agents"
        )
    return f"Release {status.value}: recommendation {recommendation}"