import httpx
import pytest
import respx
from fastapi.testclient import TestClient

from releaseguard.infrastructure.config import get_settings
from releaseguard.main import create_app


@pytest.fixture
def jira_env(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("RELEASEGUARD_JIRA_BASE_URL", "https://example.atlassian.net")
    monkeypatch.setenv("RELEASEGUARD_JIRA_EMAIL", "user@example.com")
    monkeypatch.setenv("RELEASEGUARD_JIRA_API_TOKEN", "secret-token")
    get_settings.cache_clear()
    from releaseguard.api.dependencies import get_fetch_jira_issues_use_case

    get_fetch_jira_issues_use_case.cache_clear()


def test_jira_search_unconfigured(client) -> None:
    response = client.post(
        "/api/v1/jira/issues/search",
        json={"jql": "project = REL"},
    )
    assert response.status_code == 503


@respx.mock
def test_jira_search_api_success(jira_env: None) -> None:
    base = "https://example.atlassian.net/rest/api/3"
    respx.get(f"{base}/search").mock(
        return_value=httpx.Response(
            200,
            json={
                "total": 1,
                "issues": [
                    {
                        "key": "REL-1",
                        "fields": {
                            "summary": "Demo",
                            "issuelinks": [],
                            "attachment": [],
                        },
                    }
                ],
            },
        )
    )
    respx.get(f"{base}/issue/REL-1/comment").mock(
        return_value=httpx.Response(200, json={"total": 0, "comments": []})
    )
    respx.get(f"{base}/issue/REL-1/changelog").mock(
        return_value=httpx.Response(200, json={"total": 0, "histories": []})
    )

    client = TestClient(create_app())
    response = client.post(
        "/api/v1/jira/issues/search",
        json={"jql": "project = REL", "max_issues": 5},
    )
    assert response.status_code == 200
    body = response.json()
    assert body["count"] == 1
    assert body["issues"][0]["key"] == "REL-1"