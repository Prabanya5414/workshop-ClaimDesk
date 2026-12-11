"""add single-use role invitations

Revision ID: 2ab1f43c9d71
Revises: 8f55dd5618bb
Create Date: 2026-12-10 00:00:00.000000
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "2ab1f43c9d71"
down_revision: Union[str, Sequence[str], None] = "8f55dd5618bb"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "role_invitations",
        sa.Column("invitation_id", sa.Integer(), nullable=False),
        sa.Column("token_hash", sa.String(length=64), nullable=False),
        sa.Column("role", sa.String(length=20), nullable=False),
        sa.Column("department", sa.String(length=100), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("used_at", sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint(
            "role IN ('MANAGER', 'FINANCE')",
            name="ck_role_invitations_role",
        ),
        sa.PrimaryKeyConstraint("invitation_id"),
    )
    op.create_index(
        "ix_role_invitations_token_hash",
        "role_invitations",
        ["token_hash"],
        unique=True,
    )


def downgrade() -> None:
    op.drop_index(
        "ix_role_invitations_token_hash",
        table_name="role_invitations",
    )
    op.drop_table("role_invitations")
