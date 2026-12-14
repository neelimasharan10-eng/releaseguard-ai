"""Ports (interfaces) for infrastructure adapters."""

from __future__ import annotations

from abc import ABC, abstractmethod
from pathlib import Path
from typing import TYPE_CHECKING, Any

from pydantic import BaseModel

from releaseguard.application.models import ReleaseSpecification
from releaseguard.domain.entities import ReleaseReadinessReport

if TYPE_CHECKING:
    from releaseguard.application.agents.context import AgentRunContext
    from releaseguard.application.orchestrator.schema import ConsolidatedReleaseReport
    from releaseguard.application.rules.models import RuleSnapshot
    from releaseguard.infrastructure.jira.models import JiraReleaseTicket


class ReleaseSpecLoader(ABC):
    @abstractmethod
    def load(self, source: Path | str) -> ReleaseSpecification:
        """Load and validate a release specification from a path or identifier."""


class ReadinessEvaluator(ABC):
    @abstractmethod
    def evaluate(self, spec: ReleaseSpecification) -> ReleaseReadinessReport:
        ...


class JiraIssueReader(ABC):
    @abstractmethod
    def search_issues(
        self,
        jql: str,
        *,
        max_issues: int | None = None,
        page_size: int = 50,
    ) -> list[JiraReleaseTicket]:
        """Run JQL search and return enriched issue payloads (read-only)."""


class LlmAnalyzer(ABC):
    @abstractmethod
    async def analyze(
        self,
        *,
        agent_id: str,
        system_prompt: str,
        rule_snapshot: RuleSnapshot,
        output_model: type[BaseModel],
        extra_context: dict[str, Any] | None = None,
    ) -> BaseModel:
        """Optional LLM enrichment; implementations must not fabricate evidence."""


class SpecialisedAgent(ABC):
    @property
    @abstractmethod
    def agent_id(self) -> str:
        ...

    @abstractmethod
    async def run(self, context: AgentRunContext) -> BaseModel:
        ...


class ReleaseOrchestrator(ABC):
    @abstractmethod
    async def orchestrate(
        self,
        spec: ReleaseSpecification,
        *,
        jira_issues: list[JiraReleaseTicket] | None = None,
    ) -> ConsolidatedReleaseReport:
        ...