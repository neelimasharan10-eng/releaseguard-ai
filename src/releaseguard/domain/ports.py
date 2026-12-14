"""Ports (interfaces) for infrastructure adapters."""

from __future__ import annotations

from abc import ABC, abstractmethod
from pathlib import Path
from typing import TYPE_CHECKING

from releaseguard.application.models import ReleaseSpecification
from releaseguard.domain.entities import ReleaseReadinessReport

if TYPE_CHECKING:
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