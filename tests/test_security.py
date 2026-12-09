
from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_auth_me_without_token():
    response = client.get("/auth/me")

    assert response.status_code == 401


def test_auth_me_with_valid_token():
    # Register an employee
    client.post(
        "/auth/register",
        json={
            "name": "JWT Employee",
            "email": "jwtemployee@example.com",
            "password": "Password@123"
        }
    )

    # Login to get JWT
    login_response = client.post(
        "/auth/login",
        json={
            "email": "jwtemployee@example.com",
            "password": "Password@123"
        }
    )

    token = login_response.json()["access_token"]

    # Access protected endpoint
    response = client.get(
        "/auth/me",
        headers={
            "Authorization": f"Bearer {token}"
        }
    )

    assert response.status_code == 200
    assert response.json()["email"] == "jwtemployee@example.com"
