"""Add durable conversational investigation records.

Revision ID: 20260718_0004
Revises: 20260718_0003
Create Date: 2026-07-18
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "20260718_0004"
down_revision: str | Sequence[str] | None = "20260718_0003"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def _timestamps() -> tuple[sa.Column[object], sa.Column[object]]:
    return (
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
    )


def upgrade() -> None:
    op.create_table(
        "investigation_threads",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("repository_id", sa.Uuid(), nullable=False),
        sa.Column("snapshot_id", sa.Uuid(), nullable=False),
        sa.Column("title", sa.String(length=200), nullable=False),
        *_timestamps(),
        sa.ForeignKeyConstraint(["repository_id"], ["repositories.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["snapshot_id"], ["repository_snapshots.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_investigation_threads_repository_updated",
        "investigation_threads",
        ["repository_id", "updated_at"],
    )
    op.create_table(
        "investigation_messages",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("thread_id", sa.Uuid(), nullable=False),
        sa.Column("client_message_id", sa.Uuid()),
        sa.Column("role", sa.String(length=20), nullable=False),
        sa.Column("text", sa.Text(), nullable=False),
        *_timestamps(),
        sa.CheckConstraint("role IN ('user', 'assistant')", name="ck_investigation_messages_role"),
        sa.ForeignKeyConstraint(["thread_id"], ["investigation_threads.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "thread_id", "client_message_id", name="uq_investigation_messages_client_identity"
        ),
    )
    op.create_index(
        "ix_investigation_messages_thread_created",
        "investigation_messages",
        ["thread_id", "created_at"],
    )
    op.create_table(
        "investigation_responses",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("thread_id", sa.Uuid(), nullable=False),
        sa.Column("message_id", sa.Uuid(), nullable=False),
        sa.Column("status", sa.String(length=32), nullable=False),
        sa.Column("stage", sa.String(length=100), nullable=False),
        sa.Column("attempt_count", sa.Integer(), nullable=False),
        sa.Column("payload", postgresql.JSONB(astext_type=sa.Text())),
        sa.Column("usage", postgresql.JSONB(astext_type=sa.Text())),
        sa.Column("error_code", sa.String(length=100)),
        sa.Column("error_message", sa.Text()),
        *_timestamps(),
        sa.CheckConstraint(
            "status IN ('queued', 'investigating', 'verifying', 'completed', 'failed')",
            name="ck_investigation_responses_status",
        ),
        sa.ForeignKeyConstraint(["message_id"], ["investigation_messages.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["thread_id"], ["investigation_threads.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("message_id", name="uq_investigation_responses_message"),
    )
    op.create_index(
        "ix_investigation_responses_thread_created",
        "investigation_responses",
        ["thread_id", "created_at"],
    )
    op.create_table(
        "investigation_events",
        sa.Column("sequence", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("thread_id", sa.Uuid(), nullable=False),
        sa.Column("response_id", sa.Uuid(), nullable=False),
        sa.Column("event_type", sa.String(length=100), nullable=False),
        sa.Column("payload", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        *_timestamps(),
        sa.ForeignKeyConstraint(
            ["response_id"], ["investigation_responses.id"], ondelete="CASCADE"
        ),
        sa.ForeignKeyConstraint(["thread_id"], ["investigation_threads.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("sequence"),
    )
    op.create_index(
        "ix_investigation_events_thread_sequence",
        "investigation_events",
        ["thread_id", "sequence"],
    )


def downgrade() -> None:
    op.drop_index("ix_investigation_events_thread_sequence", table_name="investigation_events")
    op.drop_table("investigation_events")
    op.drop_index("ix_investigation_responses_thread_created", table_name="investigation_responses")
    op.drop_table("investigation_responses")
    op.drop_index("ix_investigation_messages_thread_created", table_name="investigation_messages")
    op.drop_table("investigation_messages")
    op.drop_index("ix_investigation_threads_repository_updated", table_name="investigation_threads")
    op.drop_table("investigation_threads")
