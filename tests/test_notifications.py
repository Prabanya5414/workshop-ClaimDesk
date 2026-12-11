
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


def test_submitted_claim_notification_is_persisted_for_manager():
    employee = client.post(
        "/auth/register",
        json={
            "name": "Outbox Employee",
            "email": "outbox-employee@example.com",
            "password": "Password@123"
        }
    )
    assert employee.status_code == 201
    employee_token = client.post(
        "/auth/login",
        json={
            "email": "outbox-employee@example.com",
            "password": "Password@123"
        }
    ).json()["access_token"]
    manager_token = client.post(
        "/auth/login",
        json={
            "email": "manager@claimdesk.com",
            "password": "Manager@123"
        }
    ).json()["access_token"]
    headers = {"Authorization": f"Bearer {employee_token}"}

    claim = client.post(
        "/claims",
        headers=headers,
        json={
            "expenses": [
                {
                    "category": "Food",
                    "description": "Team meal",
                    "amount": "100.00"
                }
            ]
        }
    ).json()
    client.post(
        f"/claims/{claim['claim_id']}/submit",
        headers=headers,
    )

    notifications = client.get(
        "/notifications",
        headers={"Authorization": f"Bearer {manager_token}"},
    )
    assert notifications.status_code == 200
    assert any(
        item["claim_id"] == claim["claim_id"]
        for item in notifications.json()
    )
