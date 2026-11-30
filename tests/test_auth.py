
import pytest

from app import create_app


@pytest.fixture
def client():
    app = create_app()
    app.config["TESTING"] = True

    with app.test_client() as test_client:
        yield test_client


def test_health_endpoint(client):
    response = client.get("/")

    assert response.status_code == 200
    assert response.json["status"] == "running"


def test_auth_requires_token(client):
    response = client.get("/auth/me")

    assert response.status_code == 401
    assert response.json["error"] == "Authentication required"


def test_auth_rejects_empty_bearer_token(client):
    response = client.get(
        "/auth/me",
        headers={"Authorization": "Bearer "}
    )

    assert response.status_code == 401
