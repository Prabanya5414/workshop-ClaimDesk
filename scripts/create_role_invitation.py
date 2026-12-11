import argparse
import hashlib
import secrets
from datetime import datetime, timedelta, timezone

from app.db.models import RoleInvitation
from app.db.session import SessionLocal


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Create a single-use invitation for a privileged role."
    )
    parser.add_argument("--role", choices=("MANAGER", "FINANCE"), required=True)
    parser.add_argument(
        "--department",
        help="Bind a Manager invitation to this department; optional for Finance.",
    )
    args = parser.parse_args()
    if args.role == "MANAGER" and not args.department:
        parser.error("--department is required for a MANAGER invitation")

    invitation_code = secrets.token_urlsafe(32)
    now = datetime.now(timezone.utc)
    invitation = RoleInvitation(
        token_hash=hashlib.sha256(invitation_code.encode("utf-8")).hexdigest(),
        role=args.role,
        department=args.department,
        created_at=now,
        expires_at=now + timedelta(days=7),
    )
    with SessionLocal.begin() as db:
        db.add(invitation)

    print(f"Role: {args.role}")
    if args.department:
        print(f"Department: {args.department}")
    print("Expires in: 7 days")
    print(f"Invitation code (show once): {invitation_code}")


if __name__ == "__main__":
    main()
