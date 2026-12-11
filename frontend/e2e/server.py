"""An isolated API for browser tests. Never connects to the application's database."""
import os
import sys
import tempfile
from datetime import date
from decimal import Decimal
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))


def main():
    with tempfile.TemporaryDirectory(prefix="claimdesk-e2e-") as directory:
        os.environ["DATABASE_URL"] = f"sqlite:///{Path(directory).as_posix()}/test.db"
        os.environ["CLAIMDESK_SECRET_KEY"] = "isolated-browser-test-signing-key-2026-only"
        from app.core.security import hash_password
        from app.db.models import Base, Budget, User
        from app.db.session import engine, SessionLocal
        import uvicorn

        Base.metadata.create_all(engine)
        with SessionLocal.begin() as db:
            for role in ("MANAGER", "FINANCE"):
                db.add(User(name=f"Browser {role.title()}", email=f"{role.lower()}@e2e.example.com", hashed_password=hash_password("BrowserTest#2026"), role=role, department="General"))
            db.add(Budget(department="General", period_start=date.today().replace(day=1), limit_amount=Decimal("1000000.00")))
        try:
            uvicorn.run("app.main:app", host="127.0.0.1", port=8800, log_level="warning")
        finally:
            engine.dispose()


if __name__ == "__main__":
    main()
