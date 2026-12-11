import os

from sqlalchemy import select

from app.core.security import hash_password
from app.db.models import User
from app.db.session import SessionLocal


def create_test_users() -> None:
    if os.getenv("CLAIMDESK_ENV", "development").lower() == "production":
        raise RuntimeError("Demo users must not be created in production")

    users = (
        (
            os.getenv("CLAIMDESK_MANAGER_EMAIL"),
            os.getenv("CLAIMDESK_MANAGER_PASSWORD"),
            "Development Manager",
            "MANAGER",
        ),
        (
            os.getenv("CLAIMDESK_FINANCE_EMAIL"),
            os.getenv("CLAIMDESK_FINANCE_PASSWORD"),
            "Development Finance",
            "FINANCE",
        ),
    )
    if any(not email or not password for email, password, _, _ in users):
        raise RuntimeError(
            "Set manager and finance email/password environment variables"
        )

    with SessionLocal.begin() as db:
        for email, password, name, role in users:
            user = db.scalar(select(User).where(User.email == email))
            if user is None:
                db.add(
                    User(
                        name=name,
                        email=email,
                        hashed_password=hash_password(password),
                        role=role,
                        department="General",
                    )
                )
            elif user.role != role:
                raise RuntimeError(
                    f"Existing account {email} does not have the {role} role"
                )


if __name__ == "__main__":
    create_test_users()
