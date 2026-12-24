# backend/migrations/versions/d7a1c4e8f920_add_role_based_accounts.py
"""Add role-based accounts, sessions, invitations and ownership.

Revision ID: d7a1c4e8f920
Revises: 93d7a81488fb
"""

import sqlalchemy as sa
from alembic import op

revision = "d7a1c4e8f920"
down_revision = "93d7a81488fb"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "users",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("email", sa.String(320), nullable=False),
        sa.Column("full_name", sa.String(160), nullable=False),
        sa.Column("role", sa.String(30), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("password_hash", sa.String(512), nullable=True),
        sa.Column(
            "invitation_status",
            sa.String(30),
            nullable=False,
            server_default="pending",
        ),
        sa.Column("last_login_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.UniqueConstraint("email", name="uq_users_email"),
        sa.CheckConstraint(
            "role IN ('administrator', 'teacher', 'staff')",
            name="ck_users_role",
        ),
    )
    op.create_index("ix_users_role_active", "users", ["role", "is_active"])
    op.create_table(
        "auth_sessions",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column(
            "user_id",
            sa.String(36),
            sa.ForeignKey("users.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("token_hash", sa.String(64), nullable=False, unique=True),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("revoked_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
    )
    op.create_index("ix_auth_sessions_user", "auth_sessions", ["user_id", "expires_at"])
    op.create_table(
        "invitations",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column(
            "user_id",
            sa.String(36),
            sa.ForeignKey("users.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("token_hash", sa.String(64), nullable=False, unique=True),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("used_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
    )
    op.create_index("ix_invitations_user", "invitations", ["user_id", "expires_at"])
    op.add_column(
        "query_history",
        sa.Column(
            "user_id",
            sa.String(36),
            sa.ForeignKey("users.id", ondelete="SET NULL"),
            nullable=True,
        ),
    )
    op.create_index(
        "ix_query_history_user_created",
        "query_history",
        ["user_id", "created_at"],
    )
    op.create_table(
        "human_run_owners",
        sa.Column("run_id", sa.String(36), primary_key=True),
        sa.Column(
            "user_id",
            sa.String(36),
            sa.ForeignKey("users.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
    )
    op.create_index("ix_human_run_owners_user_id", "human_run_owners", ["user_id"])


def downgrade() -> None:
    op.drop_index("ix_human_run_owners_user_id", table_name="human_run_owners")
    op.drop_table("human_run_owners")
    op.drop_index("ix_query_history_user_created", table_name="query_history")
    op.drop_column("query_history", "user_id")
    op.drop_index("ix_invitations_user", table_name="invitations")
    op.drop_table("invitations")
    op.drop_index("ix_auth_sessions_user", table_name="auth_sessions")
    op.drop_table("auth_sessions")
    op.drop_index("ix_users_role_active", table_name="users")
    op.drop_table("users")
