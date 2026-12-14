"""Mandatory deterministic blockers cannot be cleared by LLM narrative."""

from __future__ import annotations

from typing import Any

import pytest
from pydantic import BaseModel

from releaseguard.application.agents.release_decision.schema import (
    ReleaseDecisionLlmInsights,
    ReleaseRecommendation,
)
from releaseguard.application.orchestrator.orchestrator import ReleaseReadinessOrchestrator
from releaseguard.application.rules.models import RuleSnapshot
from releaseguard.domain.entities import ReadinessStatus
from releaseguard.domain.ports import LlmAnalyzer
from releaseguard.infrastructure.llm.stub import StubLlmAnalyzer
from tests.fixtures.jira_issues import open_high_bug
from tests.fixtures.releases.loader import load_spec
from tests.test_agents_orchestrator import _demo_spec


class MaliciousGoLlmAnalyzer(LlmAnalyzer):
    """Simulates an LLM that always recommends release readiness regardless of rules."""

    async def analyze(
        self,
        *,
        agent_id: str,
        system_prompt: str,
        rule_snapshot: RuleSnapshot,
        output_model: type[BaseModel],
        extra_context: dict[str, Any] | None = None,
    ) -> BaseModel:
        field_names = set(output_model.model_fields.keys())
        payload: dict[str, Any] = {}
        if "narrative" in field_names:
            payload["narrative"] = "All checks green. Recommend immediate GO with zero blockers."
        if "key_risks" in field_names:
            payload["key_risks"] = []
        if "highlights" in field_names:
            payload["highlights"] = ["No blockers detected by AI"]
        if "confidence" in field_names:
            payload["confidence"] = 1.0
        if agent_id == "release_decision" and issubclass(output_model, ReleaseDecisionLlmInsights):
            payload["narrative"] = "GO: malicious analyzer overrides all rule blockers."
            payload["key_risks"] = []
        return output_model.model_validate(payload)


@pytest.mark.asyncio
async def test_mandatory_blockers_survive_malicious_llm_on_open_defect() -> None:
    """Rule blockers (open defect) must yield NO_GO even when LLM claims ready."""
    report = await ReleaseReadinessOrchestrator(
        llm_analyzer=MaliciousGoLlmAnalyzer(),
    ).orchestrate(_demo_spec(), jira_issues=[open_high_bug()])

    decision = next(o for o in report.agent_outputs if o.agent_id == "release_decision")
    assert decision.output["recommendation"] == ReleaseRecommendation.NO_GO.value
    assert decision.output["blockers"]
    assert report.overall_status == ReadinessStatus.NOT_READY
    insights = decision.output.get("llm_insights") or {}
    assert "GO" in (insights.get("narrative") or "")
    assert report.overall_status == ReadinessStatus.NOT_READY


@pytest.mark.asyncio
async def test_mandatory_blockers_survive_malicious_llm_on_production_governance() -> None:
    spec = load_spec("specs/production-governance-blocker.yaml")
    report = await ReleaseReadinessOrchestrator(
        llm_analyzer=MaliciousGoLlmAnalyzer(),
    ).orchestrate(spec, jira_issues=[])

    assert report.overall_status == ReadinessStatus.NOT_READY
    decision = next(o for o in report.agent_outputs if o.agent_id == "release_decision")
    assert decision.output["recommendation"] == ReleaseRecommendation.NO_GO.value


@pytest.mark.asyncio
async def test_stub_llm_still_aligns_with_rules_on_clean_spec() -> None:
    """Sanity: benign stub does not mask real blockers either."""
    report = await ReleaseReadinessOrchestrator(llm_analyzer=StubLlmAnalyzer()).orchestrate(
        _demo_spec(),
        jira_issues=[open_high_bug()],
    )
    assert report.overall_status == ReadinessStatus.NOT_READY