import os
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SPECS = ROOT / "specs" / "examples"


@pytest.fixture(autouse=True)
def _test_env(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("RELEASEGUARD_SPECS_DIR", str(SPECS))
    if "RELEASEGUARD_ENV" not in os.environ:
        monkeypatch.setenv("RELEASEGUARD_ENV", "development")
    from releaseguard.infrastructure.config import get_settings

    get_settings.cache_clear()
    from releaseguard.api.dependencies import get_evaluate_use_case

    get_evaluate_use_case.cache_clear()
    from releaseguard.api.dependencies import get_fetch_jira_issues_use_case

    get_fetch_jira_issues_use_case.cache_clear()
    from releaseguard.api.dependencies import get_orchestrate_use_case

    get_orchestrate_use_case.cache_clear()


@pytest.fixture
def client():
    os.environ.setdefault("RELEASEGUARD_SPECS_DIR", str(SPECS))
    from fastapi.testclient import TestClient

    from releaseguard.main import create_app

    return TestClient(create_app())