"""Dashboard assessment runner (read-only)."""

from __future__ import annotations

from dataclasses import dataclass

from releaseguard.application.models import ArtifactSpec, QualityGateSpec, ReleaseSpecification
from releaseguard.application.orchestrator.orchestrator import ReleaseReadinessOrchestrator
from releaseguard.application.orchestrator.schema import ConsolidatedReleaseReport
from releaseguard.application.use_cases import FetchReleaseTicketsByJql
from releaseguard.dashboard.demo_data import demo_done_test_task, demo_open_high_bug
from releaseguard.dashboard.jql import build_fix_version_jql
from releaseguard.infrastructure.config import Settings, get_settings
from releaseguard.infrastructure.jira.models import JiraReleaseTicket
from releaseguard.infrastructure.llm.stub import StubLlmAnalyzer


@dataclass(frozen=True)
class AssessmentResult:
    report: ConsolidatedReleaseReport
    demo_mode: bool
    jql: str | None
    jira_issues: list[JiraReleaseTicket]
    fix_version: str
    project_key: str | None


def build_release_spec_for_version(fix_version: str) -> ReleaseSpecification:
    slug = fix_version.lower().replace(" ", "-")[:40]
    return ReleaseSpecification(
        release_id=f"rg-jira-{slug}",
        version=fix_version,
        quality_gates=[
            QualityGateSpec(
                id="unit-tests",
                name="Unit test pass rate",
                required=True,
                acceptance_criteria=["Coverage >= 80% on changed packages"],
            ),
            QualityGateSpec(
                id="smoke-tests",
                name="Staging smoke suite",
                required=True,
                acceptance_criteria=["All P0 smoke scenarios green in staging"],
            ),
        ],
        artifacts=[
            ArtifactSpec(name="api-service", version=fix_version, repository="releaseguard-ai"),
        ],
        metadata={
            "owner": "qa-lead",
            "team": "release-engineering",
            "tags": ["runbook:deploy-api", "change-control-approved"],
        },
    )


def _build_orchestrator(settings: Settings) -> ReleaseReadinessOrchestrator:
    llm = StubLlmAnalyzer()
    return ReleaseReadinessOrchestrator(llm_analyzer=llm)


def _jira_reader_if_configured(settings: Settings):
    from releaseguard.infrastructure.jira.client import build_jira_client

    if not settings.jira_configured:
        return None
    return build_jira_client(settings)


async def run_read_only_assessment(
    fix_version: str,
    project_key: str | None = None,
    *,
    settings: Settings | None = None,
    max_jira_issues: int = 200,
) -> AssessmentResult:
    settings = settings or get_settings()
    version = fix_version.strip()
    if not version:
        raise ValueError("fix version is required")

    spec = build_release_spec_for_version(version)
    jql = build_fix_version_jql(version, project_key)
    orchestrator = _build_orchestrator(settings)

    if settings.jira_configured:
        fetch = FetchReleaseTicketsByJql(jira_reader=_jira_reader_if_configured(settings))
        jira_issues = fetch.execute(jql, max_issues=max_jira_issues)
        report = await orchestrator.orchestrate(spec, jira_issues=jira_issues)
        return AssessmentResult(
            report=report,
            demo_mode=False,
            jql=jql,
            jira_issues=jira_issues,
            fix_version=version,
            project_key=project_key.strip() if project_key else None,
        )

    demo_issues = [demo_open_high_bug(), demo_done_test_task()]
    report = await orchestrator.orchestrate(spec, jira_issues=demo_issues)
    return AssessmentResult(
        report=report,
        demo_mode=True,
        jql=jql,
        jira_issues=demo_issues,
        fix_version=version,
        project_key=project_key.strip() if project_key else None,
    )