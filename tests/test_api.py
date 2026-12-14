def test_health(client) -> None:
    response = client.get("/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ok"
    assert data["service"] == "releaseguard-ai"


def test_evaluate_by_path(client) -> None:
    response = client.post(
        "/api/v1/releases/evaluate",
        json={"spec_path": "minimal-release.yaml"},
    )
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ready"
    assert body["release_id"] == "rg-demo-2025-12"
    assert len(body["checks"]) >= 1


def test_evaluate_requires_input(client) -> None:
    response = client.post("/api/v1/releases/evaluate", json={})
    assert response.status_code == 422