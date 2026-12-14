"""Core domain entities (framework-agnostic)."""

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum


class ReadinessStatus(str, Enum):
    NOT_READY = "not_ready"
    AT_RISK = "at_risk"
    READY = "ready"


class CheckSeverity(str, Enum):
    BLOCKER = "blocker"
    WARNING = "warning"
    INFO = "info"


@dataclass(frozen=True)
class QualityGate:
    id: str
    name: str
    required: bool
    description: str | None = None


@dataclass(frozen=True)
class ReleaseCheckResult:
    gate_id: str
    passed: bool
    message: str
    severity: CheckSeverity = CheckSeverity.BLOCKER


@dataclass
class ReleaseReadinessReport:
    release_id: str
    version: str
    status: ReadinessStatus
    evaluated_at: datetime
    check_results: list[ReleaseCheckResult] = field(default_factory=list)
    summary: str = ""