import pytest

from releaseguard.dashboard.service import build_release_spec_for_version, run_read_only_assessment
from releaseguard.infrastructure.config import Settings


@pytest.mark.asyncio
async def test_demo_assessment_without_jira() -> None:
    settings = Settings(
        jira_base_url=None,
        jira_email=None,
        jira_api_token=None,
    )
    result = await run_read_only_assessment("2025.12.0", "PROJ", settings=settings)
    assert result.demo_mode is True
    assert result.report.version == "2025.12.0"
    assert len(result.jira_issues) == 2
    assert "fixVersion" in (result.jql or "")


def test_build_spec_uses_version() -> None:
    spec = build_release_spec_for_version("2.3.4")
    assert spec.version == "2.3.4"
    assert spec.quality_gates