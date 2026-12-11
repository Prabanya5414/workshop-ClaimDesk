
import hashlib
from datetime import datetime, timedelta, timezone

from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def add_role_invitation(role, department=None, code="a-valid-single-use-invitation"):
    from app.db.models import RoleInvitation
    from app.db.session import SessionLocal

    with SessionLocal.begin() as db:
        db.add(
            RoleInvitation(
                token_hash=hashlib.sha256(code.encode("utf-8")).hexdigest(),
                role=role,
                department=department,
                created_at=datetime.now(timezone.utc),
                expires_at=datetime.now(timezone.utc) + timedelta(days=1),
            )
        )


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
    assert response.json()["department"] == "General"


def test_privileged_role_registration_requires_matching_single_use_invitation():
    payload = {
        "name": "Data Manager",
        "email": "manager-data@example.com",
        "password": "Password@123",
        "role": "MANAGER",
        "department": "Data",
    }
    without_invitation = client.post("/auth/register", json=payload)
    assert without_invitation.status_code == 403

    add_role_invitation("MANAGER", department="Data")
    payload["invitation_code"] = "a-valid-single-use-invitation"
    registered = client.post("/auth/register", json=payload)
    assert registered.status_code == 201
    assert registered.json()["role"] == "MANAGER"
    assert registered.json()["department"] == "Data"

    login = client.post(
        "/auth/login",
        json={"email": payload["email"], "password": payload["password"]},
    )
    profile = client.get(
        "/auth/me",
        headers={"Authorization": f"Bearer {login.json()['access_token']}"},
    )
    assert login.status_code == 200
    assert profile.json()["role"] == "MANAGER"
    assert profile.json()["department"] == "Data"

    payload["email"] = "second-manager-data@example.com"
    reused_invitation = client.post("/auth/register", json=payload)
    assert reused_invitation.status_code == 403


def test_role_invitation_rejects_wrong_role_or_department():
    add_role_invitation("MANAGER", department="Data")
    base_payload = {
        "name": "Finance Applicant",
        "email": "finance-applicant@example.com",
        "password": "Password@123",
        "invitation_code": "a-valid-single-use-invitation",
    }
    wrong_role = client.post(
        "/auth/register",
        json={**base_payload, "role": "FINANCE", "department": "Data"},
    )
    wrong_department = client.post(
        "/auth/register",
        json={**base_payload, "role": "MANAGER", "department": "Finance"},
    )
    assert wrong_role.status_code == 403
    assert wrong_department.status_code == 403


def test_finance_role_registration_uses_the_same_invitation_flow():
    add_role_invitation("FINANCE")
    response = client.post(
        "/auth/register",
        json={
            "name": "Finance User",
            "email": "finance-user@example.com",
            "password": "Password@123",
            "role": "FINANCE",
            "invitation_code": "a-valid-single-use-invitation",
        },
    )
    assert response.status_code == 201
    assert response.json()["role"] == "FINANCE"


def test_register_duplicate_email():
    payload = {
        "name": "Test Employee",
        "email": "duplicate@example.com",
        "password": "Password@123"
    }
    client.post(
        "/auth/register",
        json=payload
    )
    response = client.post(
        "/auth/register",
        json=payload
    )

    assert response.status_code == 409

def test_login_user():
    client.post(
        "/auth/register",
        json={
            "name": "Test Employee",
            "email": "testemployee@example.com",
            "password": "Password@123"
        }
    )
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
    client.post(
        "/auth/register",
        json={
            "name": "Test Employee",
            "email": "wrongpassword@example.com",
            "password": "Password@123"
        }
    )
    response = client.post(
        "/auth/login",
        json={
            "email": "wrongpassword@example.com",
            "password": "WrongPassword@123"
        }
    )

    assert response.status_code == 401
