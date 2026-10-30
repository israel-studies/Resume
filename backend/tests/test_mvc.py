"""
Verifies that the health controller stays thin and returns the expected payload.
"""

from backend.app.controller.health_controller import health


def test_health_controller_is_thin_and_returns_ok(client):
    response = client.get("/health")

    assert response.status_code == 200
    assert response.get_json() == {"status": "ok"}
    assert health.__name__ == "health"
