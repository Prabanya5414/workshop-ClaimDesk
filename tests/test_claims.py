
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


def get_manager_token():
    response = client.post(
        "/auth/login",
        json={
            "email": "manager@claimdesk.com",
            "password": "Manager@123"
        }
    )
    return response.json()["access_token"]


def get_finance_token():
    response = client.post(
        "/auth/login",
        json={
            "email": "finance@claimdesk.com",
            "password": "Finance@123"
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


def test_returned_claim_can_be_updated_and_resubmitted():
    employee_token = get_employee_token()
    manager_token = get_manager_token()
    headers = {"Authorization": f"Bearer {employee_token}"}

    create_response = client.post(
        "/claims",
        headers=headers,
        json={
            "expenses": [
                {
                    "category": "Travel",
                    "description": "Taxi fare",
                    "amount": "500.00"
                }
            ]
        }
    )
    claim_id = create_response.json()["claim_id"]
    client.post(f"/claims/{claim_id}/submit", headers=headers)

    returned_response = client.post(
        f"/claims/{claim_id}/return",
        headers={"Authorization": f"Bearer {manager_token}"},
        json={"reason": "Please include the business purpose."}
    )
    assert returned_response.status_code == 200
    assert returned_response.json()["status"] == "RETURNED"
    assert returned_response.json()["review_reason"] == (
        "Please include the business purpose."
    )

    update_response = client.put(
        f"/claims/{claim_id}",
        headers=headers,
        json={
            "expenses": [
                {
                    "category": "Travel",
                    "description": "Taxi fare for client visit",
                    "amount": "500.00"
                }
            ]
        }
    )
    assert update_response.status_code == 200
    assert update_response.json()["status"] == "RETURNED"

    submit_response = client.post(
        f"/claims/{claim_id}/submit",
        headers=headers,
    )
    assert submit_response.status_code == 200
    assert submit_response.json()["status"] == "SUBMITTED"
    assert submit_response.json()["review_reason"] is None


def test_correcting_returned_claim_preserves_attached_receipts():
    from sqlalchemy import select

    from app.db.models import Receipt
    from app.db.session import SessionLocal

    employee_token = get_employee_token()
    manager_token = get_manager_token()
    employee_headers = {"Authorization": f"Bearer {employee_token}"}
    claim = client.post(
        "/claims",
        headers=employee_headers,
        json={
            "expenses": [
                {
                    "category": "Travel",
                    "description": "Taxi fare",
                    "amount": "500.00"
                }
            ]
        }
    ).json()
    claim_id = claim["claim_id"]
    expense_id = claim["expenses"][0]["expense_id"]
    uploaded = client.post(
        f"/claims/{claim_id}/receipts",
        headers=employee_headers,
        data={"expense_id": str(expense_id)},
        files={"file": ("receipt.txt", b"receipt-for-correction", "text/plain")},
    )
    assert uploaded.status_code == 201
    client.post(f"/claims/{claim_id}/submit", headers=employee_headers)
    client.post(
        f"/claims/{claim_id}/return",
        headers={"Authorization": f"Bearer {manager_token}"},
        json={"reason": "Correct the expense description."},
    )

    update = client.put(
        f"/claims/{claim_id}",
        headers=employee_headers,
        json={
            "expenses": [
                {
                    "category": "Travel",
                    "description": "Taxi fare for client visit",
                    "amount": "500.00"
                }
            ]
        }
    )
    assert update.status_code == 200
    assert update.json()["expenses"][0]["expense_id"] == expense_id

    with SessionLocal() as db:
        receipt = db.scalar(
            select(Receipt).where(Receipt.expense_id == expense_id)
        )
        assert receipt is not None

    changed_count = client.put(
        f"/claims/{claim_id}",
        headers=employee_headers,
        json={
            "expenses": [
                {
                    "category": "Travel",
                    "description": "Taxi fare for client visit",
                    "amount": "500.00"
                },
                {
                    "category": "Food",
                    "description": "Client meal",
                    "amount": "100.00"
                },
            ]
        }
    )
    assert changed_count.status_code == 409


def test_finance_approval_threshold_boundary():
    employee_token = get_employee_token()
    manager_token = get_manager_token()
    finance_token = get_finance_token()
    employee_headers = {"Authorization": f"Bearer {employee_token}"}
    manager_headers = {"Authorization": f"Bearer {manager_token}"}
    finance_headers = {"Authorization": f"Bearer {finance_token}"}

    exactly_threshold = client.post(
        "/claims",
        headers=employee_headers,
        json={
            "expenses": [
                {
                    "category": "Travel",
                    "description": "Business trip",
                    "amount": "15000.00"
                },
                {
                    "category": "Accommodation",
                    "description": "Hotel stay",
                    "amount": "10000.00"
                },
            ]
        }
    ).json()
    claim_id = exactly_threshold["claim_id"]
    client.post(f"/claims/{claim_id}/submit", headers=employee_headers)
    manager_approval = client.post(
        f"/claims/{claim_id}/approve",
        headers=manager_headers,
    )
    assert manager_approval.json()["status"] == "APPROVED"

    above_threshold = client.post(
        "/claims",
        headers=employee_headers,
        json={
            "expenses": [
                {
                    "category": "Travel",
                    "description": "Business trip",
                    "amount": "15000.00"
                },
                {
                    "category": "Accommodation",
                    "description": "Hotel stay",
                    "amount": "10000.00"
                },
                {
                    "category": "Food",
                    "description": "Business meal",
                    "amount": "1.00"
                },
            ]
        }
    ).json()
    claim_id = above_threshold["claim_id"]
    client.post(f"/claims/{claim_id}/submit", headers=employee_headers)
    manager_approval = client.post(
        f"/claims/{claim_id}/approve",
        headers=manager_headers,
    )
    assert manager_approval.json()["status"] == "MANAGER_APPROVED"

    finance_approval = client.post(
        f"/claims/{claim_id}/approve",
        headers=finance_headers,
    )
    assert finance_approval.json()["status"] == "APPROVED"


def test_manager_can_only_review_claims_from_their_department():
    import hashlib
    from datetime import datetime, timedelta, timezone

    from app.db.models import RoleInvitation
    from app.db.session import SessionLocal

    manager_invitation = "data-department-manager-invitation"
    with SessionLocal.begin() as db:
        db.add(
            RoleInvitation(
                token_hash=hashlib.sha256(
                    manager_invitation.encode("utf-8")
                ).hexdigest(),
                role="MANAGER",
                department="Data",
                created_at=datetime.now(timezone.utc),
                expires_at=datetime.now(timezone.utc) + timedelta(days=1),
            )
        )

    client.put(
        "/claims/budgets/Data",
        headers={"Authorization": f"Bearer {get_finance_token()}"},
        json={"limit_amount": "1000.00"},
    )
    employee = client.post(
        "/auth/register",
        json={
            "name": "Data Employee",
            "email": "data-employee@example.com",
            "password": "Password@123",
            "department": "Data",
        },
    ).json()
    employee_token = client.post(
        "/auth/login",
        json={
            "email": "data-employee@example.com",
            "password": "Password@123",
        },
    ).json()["access_token"]
    employee_headers = {"Authorization": f"Bearer {employee_token}"}
    claim = client.post(
        "/claims",
        headers=employee_headers,
        json={
            "expenses": [
                {
                    "category": "Travel",
                    "description": "Work trip",
                    "amount": "500.00",
                }
            ]
        },
    ).json()
    claim_id = claim["claim_id"]
    client.post(f"/claims/{claim_id}/submit", headers=employee_headers)

    manager_headers = {"Authorization": f"Bearer {get_manager_token()}"}
    assert all(
        item["claim_id"] != claim_id
        for item in client.get("/claims", headers=manager_headers).json()
    )
    assert client.get(
        f"/claims/{claim_id}",
        headers=manager_headers,
    ).status_code == 403
    assert client.post(
        f"/claims/{claim_id}/approve",
        headers=manager_headers,
    ).status_code == 403

    data_manager = client.post(
        "/auth/register",
        json={
            "name": "Data Manager",
            "email": "data-manager@example.com",
            "password": "Password@123",
            "role": "MANAGER",
            "department": "Data",
            "invitation_code": manager_invitation,
        },
    )
    assert data_manager.status_code == 201
    data_manager_token = client.post(
        "/auth/login",
        json={
            "email": "data-manager@example.com",
            "password": "Password@123",
        },
    ).json()["access_token"]
    approved = client.post(
        f"/claims/{claim_id}/approve",
        headers={"Authorization": f"Bearer {data_manager_token}"},
    )
    assert approved.status_code == 200
    assert approved.json()["status"] == "APPROVED"


def test_rejection_requires_reason_and_is_final():
    employee_token = get_employee_token()
    manager_token = get_manager_token()
    headers = {"Authorization": f"Bearer {employee_token}"}

    create_response = client.post(
        "/claims",
        headers=headers,
        json={
            "expenses": [
                {
                    "category": "Food",
                    "description": "Client lunch",
                    "amount": "250.00"
                }
            ]
        }
    )
    claim_id = create_response.json()["claim_id"]
    client.post(f"/claims/{claim_id}/submit", headers=headers)

    manager_headers = {"Authorization": f"Bearer {manager_token}"}
    missing_reason = client.post(
        f"/claims/{claim_id}/reject",
        headers=manager_headers,
    )
    assert missing_reason.status_code == 422

    rejected = client.post(
        f"/claims/{claim_id}/reject",
        headers=manager_headers,
        json={"reason": "Receipt is not itemized."},
    )
    assert rejected.status_code == 200
    assert rejected.json()["status"] == "MANAGER_REJECTED"
    assert rejected.json()["review_reason"] == "Receipt is not itemized."

    update_response = client.put(
        f"/claims/{claim_id}",
        headers=headers,
        json={
            "expenses": [
                {
                    "category": "Food",
                    "description": "Corrected lunch receipt",
                    "amount": "250.00"
                }
            ]
        }
    )
    assert update_response.status_code == 400


def test_expense_with_more_than_two_decimal_places_is_rejected():
    response = client.post(
        "/claims",
        headers={"Authorization": f"Bearer {get_employee_token()}"},
        json={
            "expenses": [
                {
                    "category": "Food",
                    "description": "Lunch",
                    "amount": "1.001"
                }
            ]
        }
    )
    assert response.status_code == 422


def test_receipt_upload_is_capped(monkeypatch):
    from app.routers import claims

    monkeypatch.setattr(claims, "MAX_RECEIPT_BYTES", 4)
    token = get_employee_token()
    create_response = client.post(
        "/claims",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "expenses": [
                {
                    "category": "Travel",
                    "description": "Business travel",
                    "amount": "3000.00"
                }
            ]
        }
    )
    claim_id = create_response.json()["claim_id"]

    response = client.post(
        f"/claims/{claim_id}/receipts",
        headers={"Authorization": f"Bearer {token}"},
        files={"file": ("receipt.txt", b"12345", "text/plain")},
    )
    assert response.status_code == 413


def test_claim_list_uses_keyset_cursor():
    token = get_employee_token()
    headers = {"Authorization": f"Bearer {token}"}
    for amount in ("100.00", "200.00"):
        client.post(
            "/claims",
            headers=headers,
            json={
                "expenses": [
                    {
                        "category": "Food",
                        "description": "Work meal",
                        "amount": amount
                    }
                ]
            }
        )

    first_page = client.get("/claims?limit=1", headers=headers)
    assert first_page.status_code == 200
    assert len(first_page.json()) == 1
    cursor = first_page.headers["X-Next-Cursor"]

    second_page = client.get(
        f"/claims?limit=1&after_id={cursor}",
        headers=headers,
    )
    assert second_page.status_code == 200
    assert len(second_page.json()) == 1
    assert second_page.json()[0]["claim_id"] < int(cursor)


def test_budget_reservation_payment_and_retries_are_idempotent():
    employee_token = get_employee_token()
    manager_token = get_manager_token()
    finance_token = get_finance_token()
    employee_headers = {"Authorization": f"Bearer {employee_token}"}
    manager_headers = {"Authorization": f"Bearer {manager_token}"}
    finance_headers = {"Authorization": f"Bearer {finance_token}"}

    claim = client.post(
        "/claims",
        headers=employee_headers,
        json={
            "expenses": [
                {
                    "category": "Food",
                    "description": "Work meal",
                    "amount": "500.00"
                }
            ]
        }
    ).json()
    claim_id = claim["claim_id"]
    client.post(f"/claims/{claim_id}/submit", headers=employee_headers)

    approval = client.post(
        f"/claims/{claim_id}/approve",
        headers=manager_headers,
    )
    assert approval.status_code == 200
    assert approval.json()["status"] == "APPROVED"

    payment = client.post(
        f"/claims/{claim_id}/pay",
        headers=finance_headers,
    )
    assert payment.status_code == 200
    assert payment.json()["status"] == "PAID"
    retry = client.post(
        f"/claims/{claim_id}/pay",
        headers=finance_headers,
    )
    assert retry.status_code == 200

    from sqlalchemy import func, select

    from app.db.models import Budget, Payment
    from app.db.session import SessionLocal
    from datetime import date

    with SessionLocal() as db:
        budget = db.scalar(
            select(Budget).where(
                Budget.department == "General",
                Budget.period_start == date.today().replace(day=1),
            )
        )
        payment_count = db.scalar(
            select(func.count()).select_from(Payment).where(
                Payment.claim_id == claim_id
            )
        )
        assert budget.reserved_amount == 0
        assert budget.spent_amount == 500
        assert payment_count == 1


def test_concurrent_budget_limit_blocks_approval_without_partial_status():
    employee_token = get_employee_token()
    manager_token = get_manager_token()
    employee_headers = {"Authorization": f"Bearer {employee_token}"}
    manager_headers = {"Authorization": f"Bearer {manager_token}"}

    client.put(
        "/claims/budgets/General",
        headers={"Authorization": f"Bearer {get_finance_token()}"},
        json={"limit_amount": "500.00"},
    )
    claim = client.post(
        "/claims",
        headers=employee_headers,
        json={
            "expenses": [
                {
                    "category": "Food",
                    "description": "Work meal",
                    "amount": "600.00"
                }
            ]
        }
    ).json()
    claim_id = claim["claim_id"]
    client.post(f"/claims/{claim_id}/submit", headers=employee_headers)

    approval = client.post(
        f"/claims/{claim_id}/approve",
        headers=manager_headers,
    )
    assert approval.status_code == 409

    current_claim = client.get(
        f"/claims/{claim_id}",
        headers=manager_headers,
    )
    assert current_claim.json()["status"] == "SUBMITTED"
