"""Application use cases."""

from datetime import UTC, datetime
from pathlib import Path

from releaseguard.application.models import ReleaseSpecification
from releaseguard.domain.entities import (
    CheckSeverity,
    QualityGate,
    ReadinessStatus,
    ReleaseCheckResult,
    ReleaseReadinessReport,
)
from releaseguard.application.orchestrator.orchestrator import ReleaseReadinessOrchestrator
from releaseguard.application.orchestrator.schema import ConsolidatedReleaseReport
from releaseguard.domain.ports import JiraIssueReader, ReadinessEvaluator, ReleaseSpecLoader
from releaseguard.infrastructure.jira.errors import JiraNotConfiguredError
from releaseguard.infrastructure.jira.models import JiraReleaseTicket


class FetchReleaseTicketsByJql:
    def __init__(self, jira_reader: JiraIssueReader | None) -> None:
        self._jira_reader = jira_reader

    def execute(self, jql: str, *, max_issues: int | None = None) -> list[JiraReleaseTicket]:
        if self._jira_reader is None:
            raise JiraNotConfiguredError(
                "Jira integration is not configured on this deployment"
            )
        return self._jira_reader.search_issues(jql, max_issues=max_issues)


class EvaluateReleaseReadiness:
    def __init__(
        self,
        spec_loader: ReleaseSpecLoader,
        evaluator: ReadinessEvaluator,
        default_specs_dir: Path,
    ) -> None:
        self._spec_loader = spec_loader
        self._evaluator = evaluator
        self._default_specs_dir = default_specs_dir

    def from_path(self, spec_path: str) -> ReleaseReadinessReport:
        resolved = self._resolve_path(spec_path)
        spec = self._spec_loader.load(resolved)
        return self._evaluator.evaluate(spec)

    def from_spec(self, spec: ReleaseSpecification) -> ReleaseReadinessReport:
        return self._evaluator.evaluate(spec)

    def _resolve_path(self, spec_path: str) -> Path:
        p = Path(spec_path)
        if p.is_absolute():
            return p
        return self._default_specs_dir / p


class RuleBasedReadinessEvaluator(ReadinessEvaluator):
    """Deterministic evaluator stub until AI/Jira integrations land."""

    def evaluate(self, spec: ReleaseSpecification) -> ReleaseReadinessReport:
        results: list[ReleaseCheckResult] = []
        blockers_failed = 0
        warnings = 0

        if not spec.artifacts:
            results.append(
                ReleaseCheckResult(
                    gate_id="artifacts-defined",
                    passed=False,
                    message="No deployable artifacts listed",
                    severity=CheckSeverity.WARNING,
                )
            )
            warnings += 1
        else:
            results.append(
                ReleaseCheckResult(
                    gate_id="artifacts-defined",
                    passed=True,
                    message=f"{len(spec.artifacts)} artifact(s) declared",
                    severity=CheckSeverity.INFO,
                )
            )

        for gate_spec in spec.quality_gates:
            gate = QualityGate(
                id=gate_spec.id,
                name=gate_spec.name,
                required=gate_spec.required,
                description=gate_spec.description,
            )
            passed, message = self._evaluate_gate(gate_spec)
            severity = CheckSeverity.BLOCKER if gate.required else CheckSeverity.WARNING
            results.append(
                ReleaseCheckResult(
                    gate_id=gate.id,
                    passed=passed,
                    message=message,
                    severity=severity,
                )
            )
            if not passed and gate.required:
                blockers_failed += 1
            elif not passed:
                warnings += 1

        if blockers_failed:
            status = ReadinessStatus.NOT_READY
            summary = f"{blockers_failed} required gate(s) not satisfied"
        elif warnings:
            status = ReadinessStatus.AT_RISK
            summary = f"Release at risk: {warnings} warning(s)"
        else:
            status = ReadinessStatus.READY
            summary = "All quality gates satisfied"

        return ReleaseReadinessReport(
            release_id=spec.release_id,
            version=spec.version,
            status=status,
            evaluated_at=datetime.now(UTC),
            check_results=results,
            summary=summary,
        )

    def _evaluate_gate(self, gate_spec) -> tuple[bool, str]:
        if not gate_spec.acceptance_criteria:
            return True, f"Gate '{gate_spec.name}' has no criteria (auto-pass)"
        # Stub: require non-empty criteria strings
        empty = [c for c in gate_spec.acceptance_criteria if not c.strip()]
        if empty:
            return False, f"Gate '{gate_spec.name}' has empty acceptance criteria"
        return True, f"Gate '{gate_spec.name}' criteria documented ({len(gate_spec.acceptance_criteria)} items)"


class OrchestrateReleaseReadiness:
    def __init__(
        self,
        spec_loader: ReleaseSpecLoader,
        orchestrator: ReleaseReadinessOrchestrator,
        fetch_jira: FetchReleaseTicketsByJql,
        default_specs_dir: Path,
    ) -> None:
        self._spec_loader = spec_loader
        self._orchestrator = orchestrator
        self._fetch_jira = fetch_jira
        self._default_specs_dir = default_specs_dir

    async def from_path(
        self,
        spec_path: str,
        *,
        jql: str | None = None,
        max_jira_issues: int | None = None,
    ) -> ConsolidatedReleaseReport:
        resolved = self._resolve_path(spec_path)
        spec = self._spec_loader.load(resolved)
        jira_issues = self._maybe_fetch_jira(jql, max_issues=max_jira_issues)
        return await self._orchestrator.orchestrate(spec, jira_issues=jira_issues)

    async def from_spec(
        self,
        spec: ReleaseSpecification,
        *,
        jql: str | None = None,
        max_jira_issues: int | None = None,
    ) -> ConsolidatedReleaseReport:
        jira_issues = self._maybe_fetch_jira(jql, max_issues=max_jira_issues)
        return await self._orchestrator.orchestrate(spec, jira_issues=jira_issues)

    def _maybe_fetch_jira(
        self, jql: str | None, *, max_issues: int | None
    ) -> list[JiraReleaseTicket] | None:
        if not jql:
            return None
        return self._fetch_jira.execute(jql, max_issues=max_issues)

    def _resolve_path(self, spec_path: str) -> Path:
        p = Path(spec_path)
        if p.is_absolute():
            return p
        return self._default_specs_dir / p