import pytest


@pytest.mark.parametrize(
    "route",
    [
        "/health",
        "/tasks",
        "/tasks/search?q=test",
        "/tasks/999999",
    ],
)
def test_en_tetes_securite(client, route):
    response = client.get(route)

    assert response.headers["X-Content-Type-Options"] == "nosniff"
    assert response.headers["Content-Security-Policy"] == "default-src 'none'"
    assert response.headers["Cache-Control"] == "no-store"
