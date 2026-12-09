
from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def get_employee_token():
    client.post(
        "/auth/register",
        json={
            "name": "Claim Employee",
            "email": "claimemployee@example.com",
            "password": "Password@123"
        }
    )

    response = client.post(
        "/auth/login",
        json={
            "email": "claimemployee@example.com",
            "password": "Password@123"
        }
    )

    return response.json()["access_token"]


def test_create_claim():
    token = get_employee_token()

    response = client.post(
        "/claims",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "expenses": [
                {
                    "category": "Travel",
                    "description": "Client office visit",
                    "amount": 5000
                }
            ]
        }
    )

    assert response.status_code == 201
    assert response.json()["status"] == "DRAFT"
    assert response.json()["total_amount"] == "5000.00"


def test_get_claims():
    token = get_employee_token()

    response = client.get(
        "/claims",
        headers={"Authorization": f"Bearer {token}"}
    )

    assert response.status_code == 200

def test_get_claim_by_id():
    token = get_employee_token()

    create_response = client.post(
        "/claims",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "expenses": [
                {
                    "category": "Travel",
                    "description": "Office visit",
                    "amount": 3000
                }
            ]
        }
    )

    claim_id = create_response.json()["claim_id"]

    response = client.get(
        f"/claims/{claim_id}",
        headers={"Authorization": f"Bearer {token}"}
    )

    assert response.status_code == 200
    assert response.json()["claim_id"] == claim_id


def test_get_nonexistent_claim():
    token = get_employee_token()

    response = client.get(
        "/claims/99999",
        headers={"Authorization": f"Bearer {token}"}
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Claim not found"

def test_submit_claim():
    token = get_employee_token()

    create_response = client.post(
        "/claims",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "expenses": [
                {
                    "category": "Travel",
                    "description": "Business trip",
                    "amount": 4000
                }
            ]
        }
    )

    claim_id = create_response.json()["claim_id"]

    response = client.post(
        f"/claims/{claim_id}/submit",
        headers={"Authorization": f"Bearer {token}"}
    )

    assert response.status_code == 200
    assert response.json()["status"] == "SUBMITTED"


def test_submit_claim_twice():
    token = get_employee_token()

    create_response = client.post(
        "/claims",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "expenses": [
                {
                    "category": "Travel",
                    "description": "Customer visit",
                    "amount": 3500
                }
            ]
        }
    )

    claim_id = create_response.json()["claim_id"]

    # First submission
    client.post(
        f"/claims/{claim_id}/submit",
        headers={"Authorization": f"Bearer {token}"}
    )

    # Second submission
    response = client.post(
        f"/claims/{claim_id}/submit",
        headers={"Authorization": f"Bearer {token}"}
    )

    assert response.status_code == 400

def test_employee_cannot_access_another_employees_claim():
    # Employee 1 creates a claim
    employee1_token = get_employee_token()

    create_response = client.post(
        "/claims",
        headers={
            "Authorization": f"Bearer {employee1_token}"
        },
        json={
            "expenses": [
                {
                    "category": "Travel",
                    "description": "Office travel",
                    "amount": 2500
                }
            ]
        }
    )

    claim_id = create_response.json()["claim_id"]

    # Employee 2 tries to access Employee 1's claim
    client.post(
        "/auth/register",
        json={
            "name": "Second Employee",
            "email": "secondemployee@example.com",
            "password": "Password@123"
        }
    )

    login_response = client.post(
        "/auth/login",
        json={
            "email": "secondemployee@example.com",
            "password": "Password@123"
        }
    )

    employee2_token = login_response.json()["access_token"]

    response = client.get(
        f"/claims/{claim_id}",
        headers={
            "Authorization": f"Bearer {employee2_token}"
        }
    )

    assert response.status_code == 403

def test_upload_receipt():
    token = get_employee_token()

    create_response = client.post(
        "/claims",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "expenses": [
                {
                    "category": "Travel",
                    "description": "Business travel",
                    "amount": 3000
                }
            ]
        }
    )

    claim_id = create_response.json()["claim_id"]

    response = client.post(
        f"/claims/{claim_id}/receipts",
        headers={"Authorization": f"Bearer {token}"},
        files={
            "file": (
                "receipt.txt",
                b"Sample receipt content",
                "text/plain"
            )
        }
    )

    assert response.status_code == 201
    assert response.json()["filename"] == "receipt.txt"


def test_upload_duplicate_receipt():
    token = get_employee_token()

    create_response = client.post(
        "/claims",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "expenses": [
                {
                    "category": "Travel",
                    "description": "Client visit",
                    "amount": 2000
                }
            ]
        }
    )

    claim_id = create_response.json()["claim_id"]

    receipt = {
        "file": (
            "receipt.txt",
            b"Duplicate receipt content",
            "text/plain"
        )
    }

    # First upload
    first_response = client.post(
        f"/claims/{claim_id}/receipts",
        headers={"Authorization": f"Bearer {token}"},
        files=receipt
    )

    # Second upload with identical content
    second_response = client.post(
        f"/claims/{claim_id}/receipts",
        headers={"Authorization": f"Bearer {token}"},
        files=receipt
    )

    assert first_response.status_code == 201
    assert second_response.status_code == 409
