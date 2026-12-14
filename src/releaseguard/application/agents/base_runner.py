"""Shared runner pipeline: rules phase then optional LLM phase."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from pydantic import BaseModel

from releaseguard.application.agents.context import AgentRunContext
from releaseguard.application.rules.models import RuleSnapshot
from releaseguard.domain.ports import LlmAnalyzer, SpecialisedAgent


class BaseSpecialisedAgentRunner(SpecialisedAgent):
    def __init__(
        self,
        *,
        agent_id: str,
        system_prompt: str,
        rules_fn: Callable[..., RuleSnapshot],
        output_model: type[BaseModel],
        llm_analyzer: LlmAnalyzer,
        llm_insights_model: type[BaseModel],
    ) -> None:
        self._agent_id = agent_id
        self._system_prompt = system_prompt
        self._rules_fn = rules_fn
        self._output_model = output_model
        self._llm = llm_analyzer
        self._llm_insights_model = llm_insights_model

    @property
    def agent_id(self) -> str:
        return self._agent_id

    async def run(self, context: AgentRunContext) -> BaseModel:
        rule_snapshot = self._run_rules(context)
        llm_insights = await self._llm.analyze(
            agent_id=self._agent_id,
            system_prompt=self._system_prompt,
            rule_snapshot=rule_snapshot,
            output_model=self._llm_insights_model,
            extra_context={"spec_id": context.spec.release_id},
        )
        return self._assemble_output(context, rule_snapshot, llm_insights)

    def _run_rules(self, context: AgentRunContext) -> RuleSnapshot:
        return self._rules_fn(context)

    def _assemble_output(
        self,
        context: AgentRunContext,
        rule_snapshot: RuleSnapshot,
        llm_insights: BaseModel,
    ) -> BaseModel:
        raise NotImplementedError


def snapshot_status(rule_snapshot: RuleSnapshot) -> tuple[bool, list[str]]:
    """Return whether agent passes rule phase and blocker messages."""
    blockers = [
        f.message
        for f in rule_snapshot.findings
        if not f.passed and f.severity.value == "blocker"
    ]
    return len(blockers) == 0, blockers


def count_open_defects(context: AgentRunContext) -> tuple[int, int]:
    from releaseguard.application.rules.defect_risk import (
        _is_defect,
        _is_done,
        _is_high_priority,
    )

    defects = [i for i in context.jira.issues if _is_defect(i)]
    open_defects = [i for i in defects if not _is_done(i)]
    high = [i for i in open_defects if _is_high_priority(i)]
    return len(open_defects), len(high)


def build_field_kwargs(model: type[BaseModel], **values: Any) -> dict[str, Any]:
    return {k: v for k, v in values.items() if k in model.model_fields}