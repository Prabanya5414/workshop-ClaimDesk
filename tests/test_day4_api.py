from datetime import date
from decimal import Decimal
import asyncio

import pytest

from app.db.models import Budget
from app.db.session import SessionLocal


def login(client, email, password):
    response = client.post(
        "/auth/login", json={"email": email, "password": password}
    )
    assert response.status_code == 200
    return {"Authorization": f"Bearer {response.json()['access_token']}"}


def employee(client):
    client.post(
        "/auth/register",
        json={
            "name": "Day Four Employee",
            "email": "day4@example.com",
            "password": "DayFourTest#2026",
        },
    )
    return login(client, "day4@example.com", "DayFourTest#2026")


def test_finance_can_read_current_budgets_without_mutating_them(client):
    with SessionLocal.begin() as db:
        db.add(Budget(
            department="Historic", period_start=date(2000, 1, 1),
            limit_amount=Decimal("10.00"),
        ))
    headers = login(client, "finance@claimdesk.com", "Finance@123")
    response = client.get("/claims/budgets", headers=headers)
    assert response.status_code == 200
    assert [item["department"] for item in response.json()] == ["General"]
    assert response.json()[0]["limit_amount"] == "1000000.00"
    assert response.json()[0]["reserved_amount"] == "0.00"


@pytest.mark.parametrize("role", ["EMPLOYEE", "MANAGER"])
def test_budget_read_is_finance_only(client, role):
    headers = employee(client) if role == "EMPLOYEE" else login(
        client, "manager@claimdesk.com", "Manager@123"
    )
    assert client.get("/claims/budgets", headers=headers).status_code == 403


def test_budget_read_requires_authentication(client):
    assert client.get("/claims/budgets").status_code == 401


def test_only_notification_recipient_can_mark_it_read_and_retry(client):
    employee_headers = employee(client)
    manager_headers = login(client, "manager@claimdesk.com", "Manager@123")
    claim = client.post("/claims", headers=employee_headers, json={
        "expenses": [{"category": "Food", "description": "Team lunch", "amount": "100.00"}],
    }).json()
    client.post(f"/claims/{claim['claim_id']}/submit", headers=employee_headers)
    notification = client.get("/notifications", headers=manager_headers).json()[0]
    path = f"/notifications/{notification['notification_id']}/read"
    assert notification["is_read"] is False
    assert client.patch(path, headers=employee_headers).status_code == 404
    assert client.patch(path).status_code == 401
    for _ in range(2):
        response = client.patch(path, headers=manager_headers)
        assert response.status_code == 200
        assert response.json()["is_read"] is True
    assert client.get("/notifications", headers=manager_headers).json()[0]["is_read"] is True


def test_unknown_notification_returns_not_found(client):
    headers = login(client, "manager@claimdesk.com", "Manager@123")
    assert client.patch("/notifications/999999/read", headers=headers).status_code == 404


def test_claim_status_filter_applies_before_pagination_and_preserves_access(client):
    headers = employee(client)
    claim_ids = []
    for _ in range(3):
        response = client.post("/claims", headers=headers, json={
            "expenses": [{"category": "Food", "description": "Work lunch", "amount": "100.00"}],
        })
        assert response.status_code == 201
        claim_ids.append(response.json()["claim_id"])
    client.post(f"/claims/{claim_ids[0]}/submit", headers=headers)
    response = client.get("/claims?status=SUBMITTED&limit=1", headers=headers)
    assert response.status_code == 200
    assert [item["claim_id"] for item in response.json()] == [claim_ids[0]]
    client.post("/auth/register", json={
        "name": "Other Employee", "email": "other-day4@example.com", "password": "DayFourTest#2026",
    })
    other = login(client, "other-day4@example.com", "DayFourTest#2026")
    assert client.get("/claims?status=SUBMITTED", headers=other).json() == []
    assert client.get("/claims?status=INVALID", headers=headers).status_code == 422


def test_notification_stream_flushes_immediately_without_pending_events():
    from app.services.notification_service import notification_stream

    async def check():
        stream = notification_stream("nobody@example.com")
        try:
            assert await asyncio.wait_for(anext(stream), timeout=1) == ": connected\n\n"
        finally:
            await stream.aclose()

    asyncio.run(check())
