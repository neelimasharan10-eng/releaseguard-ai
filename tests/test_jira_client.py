import httpx
import pytest
import respx

from releaseguard.infrastructure.config import Settings, get_settings
from releaseguard.infrastructure.jira.client import JiraReadOnlyClient
from releaseguard.infrastructure.jira.errors import JiraNotConfiguredError, JiraReadOnlyViolation
from releaseguard.infrastructure.jira.http import JiraHttpClient


def _jira_settings(**overrides: object) -> Settings:
    data = {
        "jira_base_url": "https://example.atlassian.net",
        "jira_email": "user@example.com",
        "jira_api_token": "secret-token",
    }
    data.update(overrides)
    return Settings(**data)  # type: ignore[arg-type]


@respx.mock
def test_search_paginates_and_fetches_comments_and_changelog() -> None:
    base = "https://example.atlassian.net/rest/api/3"
    respx.get(f"{base}/search").mock(
        side_effect=[
            httpx.Response(
                200,
                json={
                    "startAt": 0,
                    "maxResults": 1,
                    "total": 2,
                    "issues": [
                        {
                            "key": "REL-1",
                            "id": "10001",
                            "fields": {
                                "summary": "Release ticket",
                                "description": {
                                    "type": "doc",
                                    "content": [
                                        {
                                            "type": "paragraph",
                                            "content": [{"type": "text", "text": "Desc"}],
                                        }
                                    ],
                                },
                                "status": {
                                    "name": "In Progress",
                                    "statusCategory": {"name": "In Progress"},
                                },
                                "priority": {"id": "3", "name": "Medium"},
                                "assignee": {"accountId": "a1", "displayName": "Alex"},
                                "issuelinks": [],
                                "attachment": [],
                            },
                        }
                    ],
                },
            ),
            httpx.Response(
                200,
                json={
                    "startAt": 1,
                    "maxResults": 1,
                    "total": 2,
                    "issues": [
                        {
                            "key": "REL-2",
                            "id": "10002",
                            "fields": {
                                "summary": "Second",
                                "description": None,
                                "status": None,
                                "priority": None,
                                "assignee": None,
                                "issuelinks": [],
                                "attachment": [],
                            },
                        }
                    ],
                },
            ),
        ]
    )
    respx.get(f"{base}/issue/REL-1/comment").mock(
        return_value=httpx.Response(
            200,
            json={
                "startAt": 0,
                "maxResults": 50,
                "total": 1,
                "comments": [
                    {
                        "id": "10",
                        "body": {"type": "doc", "content": [{"type": "text", "text": "LGTM"}]},
                        "created": "2025-01-01T10:00:00.000+0000",
                    }
                ],
            },
        )
    )
    respx.get(f"{base}/issue/REL-2/comment").mock(
        return_value=httpx.Response(200, json={"total": 0, "comments": []})
    )
    respx.get(f"{base}/issue/REL-1/changelog").mock(
        return_value=httpx.Response(200, json={"total": 0, "histories": []})
    )
    respx.get(f"{base}/issue/REL-2/changelog").mock(
        return_value=httpx.Response(200, json={"total": 0, "histories": []})
    )

    client = JiraReadOnlyClient(_jira_settings())
    tickets = client.search_issues("project = REL", page_size=1)
    client.close()

    assert len(tickets) == 2
    assert tickets[0].key == "REL-1"
    assert tickets[0].description_plain == "Desc"
    assert tickets[0].status is not None and tickets[0].status.name == "In Progress"
    assert len(tickets[0].comments) == 1
    assert tickets[0].comments[0].body_plain == "LGTM"
    assert tickets[1].assignee is None
    assert tickets[1].acceptance_criteria_plain is None


@respx.mock
def test_acceptance_criteria_from_custom_field() -> None:
    base = "https://example.atlassian.net/rest/api/3"
    respx.get(f"{base}/search").mock(
        return_value=httpx.Response(
            200,
            json={
                "total": 1,
                "issues": [
                    {
                        "key": "REL-9",
                        "fields": {
                            "summary": "AC",
                            "customfield_10042": {
                                "type": "doc",
                                "content": [{"type": "text", "text": "Must pass tests"}],
                            },
                            "issuelinks": [],
                            "attachment": [],
                        },
                    }
                ],
            },
        )
    )
    respx.get(f"{base}/issue/REL-9/comment").mock(
        return_value=httpx.Response(200, json={"total": 0, "comments": []})
    )
    respx.get(f"{base}/issue/REL-9/changelog").mock(
        return_value=httpx.Response(200, json={"total": 0, "histories": []})
    )

    settings = _jira_settings(jira_acceptance_criteria_field_id="customfield_10042")
    client = JiraReadOnlyClient(settings)
    tickets = client.search_issues("key = REL-9")
    client.close()

    assert tickets[0].acceptance_criteria_plain == "Must pass tests"


@respx.mock
def test_retries_on_503(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("releaseguard.infrastructure.jira.http.time.sleep", lambda _: None)
    base = "https://example.atlassian.net/rest/api/3"
    route = respx.get(f"{base}/search")
    route.mock(
        side_effect=[
            httpx.Response(503, text="unavailable"),
            httpx.Response(
                200,
                json={"total": 0, "issues": []},
            ),
        ]
    )

    http = JiraHttpClient(
        "https://example.atlassian.net",
        auth=httpx.BasicAuth("user@example.com", "token"),
    )
    payload = http.get("search", params={"jql": "project = X", "startAt": 0, "maxResults": 1})
    http.close()
    assert payload["issues"] == []


def test_readonly_blocks_post() -> None:
    http = JiraHttpClient(
        "https://example.atlassian.net",
        auth=httpx.BasicAuth("user@example.com", "token"),
    )
    with pytest.raises(JiraReadOnlyViolation):
        http._request("POST", "issue")  # noqa: SLF001
    http.close()


def test_client_inactive_without_config(monkeypatch: pytest.MonkeyPatch) -> None:
    get_settings.cache_clear()
    monkeypatch.delenv("RELEASEGUARD_JIRA_BASE_URL", raising=False)
    settings = Settings()
    assert settings.jira_configured is False
    with pytest.raises(JiraNotConfiguredError):
        JiraReadOnlyClient(settings)