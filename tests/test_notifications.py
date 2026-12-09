
from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_get_notifications_without_token():
    response = client.get("/notifications")

    assert response.status_code == 401


def test_get_notifications_with_valid_token():
    # Register employee
    client.post(
        "/auth/register",
        json={
            "name": "Notification User",
            "email": "notification@example.com",
            "password": "Password@123"
        }
    )

    # Login employee
    login_response = client.post(
        "/auth/login",
        json={
            "email": "notification@example.com",
            "password": "Password@123"
        }
    )

    token = login_response.json()["access_token"]

    response = client.get(
        "/notifications",
        headers={
            "Authorization": f"Bearer {token}"
        }
    )

    assert response.status_code == 200
    assert isinstance(response.json(), list)
