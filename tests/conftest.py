import os

os.environ["DATABASE_URL"] = "sqlite+pysqlite:///:memory:"
os.environ["CLAIMDESK_SECRET_KEY"] = (
    "test-only-signing-key-with-at-least-32-bytes"
)

import pytest
from fastapi.testclient import TestClient

from app.core.security import hash_password
from app.db.models import Base, Budget, User
from app.db.session import SessionLocal, engine
from app.main import app


@pytest.fixture(autouse=True)
def reset_database():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)

    with SessionLocal() as db:
        db.add_all(
            [
                User(
                    user_id=100,
                    name="Test Manager",
                    email="manager@claimdesk.com",
                    hashed_password=hash_password("Manager@123"),
                    role="MANAGER",
                    department="General",
                ),
                User(
                    user_id=101,
                    name="Test Finance",
                    email="finance@claimdesk.com",
                    hashed_password=hash_password("Finance@123"),
                    role="FINANCE",
                    department="General",
                ),
            ]
        )
        from datetime import date
        from decimal import Decimal

        db.add(
            Budget(
                department="General",
                period_start=date.today().replace(day=1),
                limit_amount=Decimal("1000000.00"),
                reserved_amount=Decimal("0.00"),
                spent_amount=Decimal("0.00"),
            )
        )
        db.commit()
    yield
    Base.metadata.drop_all(bind=engine)


@pytest.fixture
def client():
    with TestClient(app) as test_client:
        yield test_client
