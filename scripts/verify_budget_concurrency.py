import threading
import uuid
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from decimal import Decimal

from fastapi import HTTPException
from sqlalchemy import select

from app.db.models import Budget, Claim, User
from app.db.session import SessionLocal, engine
from app.routers.claims import _reserve_budget


def main() -> None:
    if engine.dialect.name != "postgresql":
        raise SystemExit("This check requires PostgreSQL.")

    department = f"Concurrency-{uuid.uuid4().hex[:12]}"
    period_start = date.today().replace(day=1)
    with SessionLocal.begin() as db:
        employee = User(
            name="Budget lock check",
            email=f"{uuid.uuid4().hex}@example.invalid",
            hashed_password="not-a-login-hash",
            role="EMPLOYEE",
            department=department,
        )
        db.add(employee)
        db.flush()
        db.add(
            Budget(
                department=department,
                period_start=period_start,
                limit_amount=Decimal("100.00"),
                reserved_amount=Decimal("0.00"),
                spent_amount=Decimal("0.00"),
            )
        )
        claims = [
            Claim(
                employee_id=employee.user_id,
                total_amount=Decimal("60.00"),
                status="MANAGER_APPROVED",
            )
            for _ in range(2)
        ]
        db.add_all(claims)
        db.flush()
        employee_id = employee.user_id
        claim_ids = [claim.claim_id for claim in claims]
        budget_id = db.scalar(
            select(Budget.budget_id).where(Budget.department == department)
        )

    start_together = threading.Barrier(2)

    def reserve(claim_id: int) -> bool:
        with SessionLocal.begin() as db:
            claim = db.scalar(
                select(Claim)
                .where(Claim.claim_id == claim_id)
                .with_for_update()
            )
            start_together.wait(timeout=10)
            try:
                _reserve_budget(db, claim)
            except HTTPException as error:
                if error.status_code != 409:
                    raise
                return False
            return True

    try:
        with ThreadPoolExecutor(max_workers=2) as executor:
            results = list(executor.map(reserve, claim_ids))
        with SessionLocal() as db:
            budget = db.get(Budget, budget_id)
            assert sum(results) == 1, results
            assert budget.reserved_amount == Decimal("60.00")
            print(
                "Concurrent approvals accepted one claim and reserved "
                f"{budget.reserved_amount} of {budget.limit_amount}."
            )
    finally:
        with SessionLocal.begin() as db:
            db.execute(
                Claim.__table__.delete().where(
                    Claim.claim_id.in_(claim_ids)
                )
            )
            db.execute(User.__table__.delete().where(User.user_id == employee_id))
            db.execute(Budget.__table__.delete().where(Budget.budget_id == budget_id))


if __name__ == "__main__":
    main()
