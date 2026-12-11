import uuid
from datetime import date, datetime, timezone
from decimal import Decimal

from sqlalchemy import (
    JSON,
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    String,
    Text,
    Uuid,
    UniqueConstraint,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class Base(DeclarativeBase):
    pass


class User(Base):
    __tablename__ = "users"
    __table_args__ = (
        CheckConstraint(
            "role IN ('EMPLOYEE', 'MANAGER', 'FINANCE')",
            name="ck_users_role",
        ),
    )

    user_id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(50), nullable=False)
    email: Mapped[str] = mapped_column(String(320), nullable=False, unique=True)
    hashed_password: Mapped[str] = mapped_column(String(255), nullable=False)
    role: Mapped[str] = mapped_column(String(20), nullable=False)
    department: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
        default="General",
    )

    claims: Mapped[list["Claim"]] = relationship(
        back_populates="employee",
        cascade="all, delete-orphan",
    )


class RoleInvitation(Base):
    __tablename__ = "role_invitations"
    __table_args__ = (
        CheckConstraint(
            "role IN ('MANAGER', 'FINANCE')",
            name="ck_role_invitations_role",
        ),
        Index("ix_role_invitations_token_hash", "token_hash", unique=True),
    )

    invitation_id: Mapped[int] = mapped_column(Integer, primary_key=True)
    token_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    role: Mapped[str] = mapped_column(String(20), nullable=False)
    department: Mapped[str | None] = mapped_column(String(100))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
    )
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    used_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class Claim(Base):
    __tablename__ = "claims"
    __table_args__ = (
        CheckConstraint("total_amount > 0", name="ck_claims_total_positive"),
        CheckConstraint(
            "status IN ('DRAFT', 'SUBMITTED', 'MANAGER_APPROVED', "
            "'MANAGER_REJECTED', 'FINANCE_APPROVED', 'FINANCE_REJECTED', "
            "'RETURNED', 'APPROVED', 'PAID')",
            name="ck_claims_status",
        ),
        Index(
            "ix_claims_submitted_created",
            "created_at",
            "claim_id",
            postgresql_where=text("status = 'SUBMITTED'"),
            sqlite_where=text("status = 'SUBMITTED'"),
            postgresql_include=["employee_id", "total_amount"],
        ),
        Index("ix_claims_employee_cursor", "employee_id", "claim_id"),
    )

    claim_id: Mapped[int] = mapped_column(Integer, primary_key=True)
    employee_id: Mapped[int] = mapped_column(
        ForeignKey("users.user_id", ondelete="RESTRICT"),
        nullable=False,
    )
    budget_id: Mapped[int | None] = mapped_column(
        ForeignKey("budgets.budget_id", ondelete="RESTRICT"),
    )
    total_amount: Mapped[Decimal] = mapped_column(
        Numeric(12, 2),
        nullable=False,
    )
    status: Mapped[str] = mapped_column(
        String(30),
        nullable=False,
        default="DRAFT",
    )
    review_reason: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
    )

    employee: Mapped[User] = relationship(back_populates="claims")
    expenses: Mapped[list["ExpenseLine"]] = relationship(
        back_populates="claim",
        cascade="all, delete-orphan",
        order_by="ExpenseLine.expense_id",
    )
    payment: Mapped["Payment | None"] = relationship(
        back_populates="claim",
        uselist=False,
    )


class ExpenseLine(Base):
    __tablename__ = "expense_lines"
    __table_args__ = (
        CheckConstraint("amount > 0", name="ck_expense_lines_amount_positive"),
        CheckConstraint(
            "category IN ('Travel', 'Food', 'Accommodation', 'Office Supplies')",
            name="ck_expense_lines_category",
        ),
        Index("ix_expense_lines_claim", "claim_id"),
    )

    expense_id: Mapped[int] = mapped_column(Integer, primary_key=True)
    claim_id: Mapped[int] = mapped_column(
        ForeignKey("claims.claim_id", ondelete="CASCADE"),
        nullable=False,
    )
    category: Mapped[str] = mapped_column(String(50), nullable=False)
    description: Mapped[str] = mapped_column(String(500), nullable=False)
    amount: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)

    claim: Mapped[Claim] = relationship(back_populates="expenses")
    receipts: Mapped[list["Receipt"]] = relationship(
        back_populates="expense",
        cascade="all, delete-orphan",
    )


class Receipt(Base):
    __tablename__ = "receipts"
    __table_args__ = (
        UniqueConstraint("file_hash", name="uq_receipts_file_hash"),
        Index("ix_receipts_expense_id", "expense_id"),
    )

    receipt_id: Mapped[int] = mapped_column(Integer, primary_key=True)
    expense_id: Mapped[int] = mapped_column(
        ForeignKey("expense_lines.expense_id", ondelete="CASCADE"),
        nullable=False,
    )
    file_name: Mapped[str] = mapped_column(String(255), nullable=False)
    file_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    uploaded_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
    )

    expense: Mapped[ExpenseLine] = relationship(back_populates="receipts")


class Budget(Base):
    __tablename__ = "budgets"
    __table_args__ = (
        UniqueConstraint(
            "department",
            "period_start",
            name="uq_budgets_department_period",
        ),
        CheckConstraint("limit_amount >= 0", name="ck_budgets_limit_nonnegative"),
        CheckConstraint(
            "reserved_amount >= 0",
            name="ck_budgets_reserved_nonnegative",
        ),
        CheckConstraint("spent_amount >= 0", name="ck_budgets_spent_nonnegative"),
        CheckConstraint(
            "reserved_amount + spent_amount <= limit_amount",
            name="ck_budgets_not_overspent",
        ),
    )

    budget_id: Mapped[int] = mapped_column(Integer, primary_key=True)
    department: Mapped[str] = mapped_column(String(100), nullable=False)
    period_start: Mapped[date] = mapped_column(Date, nullable=False)
    limit_amount: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    reserved_amount: Mapped[Decimal] = mapped_column(
        Numeric(12, 2),
        nullable=False,
        default=Decimal("0.00"),
    )
    spent_amount: Mapped[Decimal] = mapped_column(
        Numeric(12, 2),
        nullable=False,
        default=Decimal("0.00"),
    )


class Payment(Base):
    __tablename__ = "payments"
    __table_args__ = (
        UniqueConstraint("claim_id", name="uq_payments_claim_id"),
        UniqueConstraint("idempotency_key", name="uq_payments_idempotency_key"),
        CheckConstraint("amount > 0", name="ck_payments_amount_positive"),
    )

    payment_id: Mapped[int] = mapped_column(Integer, primary_key=True)
    claim_id: Mapped[int] = mapped_column(
        ForeignKey("claims.claim_id", ondelete="RESTRICT"),
        nullable=False,
    )
    idempotency_key: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        nullable=False,
        default=uuid.uuid4,
    )
    amount: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    paid_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
    )

    claim: Mapped[Claim] = relationship(back_populates="payment")


class Notification(Base):
    __tablename__ = "notifications"
    __table_args__ = (
        Index("ix_notifications_recipient_created", "recipient", "created_at"),
    )

    notification_id: Mapped[int] = mapped_column(Integer, primary_key=True)
    recipient: Mapped[str] = mapped_column(
        ForeignKey("users.email", ondelete="CASCADE"),
        nullable=False,
    )
    claim_id: Mapped[int] = mapped_column(
        ForeignKey("claims.claim_id", ondelete="CASCADE"),
        nullable=False,
    )
    message: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
    )
    is_read: Mapped[bool] = mapped_column(nullable=False, default=False)


class OutboxEvent(Base):
    __tablename__ = "outbox_events"
    __table_args__ = (
        CheckConstraint("attempts >= 0", name="ck_outbox_attempts_nonnegative"),
        Index(
            "ix_outbox_pending_created",
            "created_at",
            postgresql_where=text("delivered_at IS NULL"),
            sqlite_where=text("delivered_at IS NULL"),
        ),
    )

    event_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )
    event_type: Mapped[str] = mapped_column(String(100), nullable=False)
    payload: Mapped[dict] = mapped_column(
        JSON().with_variant(JSONB, "postgresql"),
        nullable=False,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
    )
    delivered_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    attempts: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
