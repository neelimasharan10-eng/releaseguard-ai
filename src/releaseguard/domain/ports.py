"""Ports (interfaces) for infrastructure adapters."""

from __future__ import annotations

from abc import ABC, abstractmethod
from pathlib import Path

from releaseguard.application.models import ReleaseSpecification
from releaseguard.domain.entities import ReleaseReadinessReport


class ReleaseSpecLoader(ABC):
    @abstractmethod
    def load(self, source: Path | str) -> ReleaseSpecification:
        """Load and validate a release specification from a path or identifier."""


class ReadinessEvaluator(ABC):
    @abstractmethod
    def evaluate(self, spec: ReleaseSpecification) -> ReleaseReadinessReport:
        ...