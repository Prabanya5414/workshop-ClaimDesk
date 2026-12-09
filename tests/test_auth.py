
from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_register_user():
    response = client.post(
        "/auth/register",
        json={
            "name": "Test Employee",
            "email": "testemployee@example.com",
            "password": "Password@123"
        }
    )

    assert response.status_code == 201
    assert response.json()["name"] == "Test Employee"
    assert response.json()["role"] == "EMPLOYEE"


def test_register_duplicate_email():
    response = client.post(
        "/auth/register",
        json={
            "name": "Test Employee",
            "email": "testemployee@example.com",
            "password": "Password@123"
        }
    )

    assert response.status_code == 409

def test_login_user():
    response = client.post(
        "/auth/login",
        json={
            "email": "testemployee@example.com",
            "password": "Password@123"
        }
    )

    assert response.status_code == 200
    assert "access_token" in response.json()
    assert response.json()["token_type"] == "bearer"


def test_login_with_wrong_password():
    response = client.post(
        "/auth/login",
        json={
            "email": "testemployee@example.com",
            "password": "WrongPassword@123"
        }
    )

    assert response.status_code == 401
