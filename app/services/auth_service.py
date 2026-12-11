import hashlib
from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy import update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.security import hash_password, verify_password
from app.db.models import RoleInvitation, User


class InvalidRoleInvitationError(ValueError):
    pass


def register_user(db: Session, user_data) -> User | None:
    if user_data.role != "EMPLOYEE":
        if not user_data.invitation_code:
            raise InvalidRoleInvitationError(
                "A valid invitation is required for this role"
            )

        token_hash = hashlib.sha256(
            user_data.invitation_code.encode("utf-8")
        ).hexdigest()
        invitation = db.scalar(
            select(RoleInvitation)
            .where(RoleInvitation.token_hash == token_hash)
            .with_for_update()
        )
        now = datetime.now(timezone.utc)
        if (
            invitation is None
            or invitation.role != user_data.role
            or (
                invitation.department is not None
                and invitation.department != user_data.department
            )
            or invitation.used_at is not None
        ):
            raise InvalidRoleInvitationError(
                "A valid invitation is required for this role and department"
            )

        expiry = invitation.expires_at
        if expiry.tzinfo is None:
            expiry = expiry.replace(tzinfo=timezone.utc)
        if expiry <= now:
            raise InvalidRoleInvitationError("The role invitation has expired")

        result = db.execute(
            update(RoleInvitation)
            .where(
                RoleInvitation.invitation_id == invitation.invitation_id,
                RoleInvitation.used_at.is_(None),
                RoleInvitation.expires_at > now,
            )
            .values(used_at=now)
            .execution_options(synchronize_session=False)
        )
        if result.rowcount != 1:
            raise InvalidRoleInvitationError(
                "This role invitation has already been used or has expired"
            )

    user = User(
        name=user_data.name,
        email=str(user_data.email),
        hashed_password=hash_password(user_data.password),
        role=user_data.role,
        department=user_data.department,
    )
    db.add(user)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        return None

    db.refresh(user)
    return user


def authenticate_user(db: Session, email: str, password: str) -> User | None:
    user = db.scalar(select(User).where(User.email == email))
    if user is None or not verify_password(password, user.hashed_password):
        return None
    return user


def user_response_data(user: User) -> dict:
    return {
        "user_id": user.user_id,
        "name": user.name,
        "email": user.email,
        "role": user.role,
        "department": user.department,
    }
