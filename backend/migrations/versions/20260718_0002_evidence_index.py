"""Create the repository evidence index.

Revision ID: 20260718_0002
Revises: 20260718_0001
Create Date: 2026-07-18
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "20260718_0002"
down_revision: str | Sequence[str] | None = "20260718_0001"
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
        "source_files",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("snapshot_id", sa.Uuid(), nullable=False),
        sa.Column("path", sa.String(length=2_000), nullable=False),
        sa.Column("language", sa.String(length=50), nullable=False),
        sa.Column("size", sa.Integer(), nullable=False),
        sa.Column("content_hash", sa.String(length=64), nullable=False),
        sa.Column("line_count", sa.Integer(), nullable=False),
        *_timestamps(),
        sa.ForeignKeyConstraint(["snapshot_id"], ["repository_snapshots.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("snapshot_id", "path", name="uq_source_files_snapshot_path"),
    )
    op.create_index(
        "ix_source_files_snapshot_language", "source_files", ["snapshot_id", "language"]
    )
    op.create_table(
        "source_symbols",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("snapshot_id", sa.Uuid(), nullable=False),
        sa.Column("file_id", sa.Uuid(), nullable=False),
        sa.Column("symbol_key", sa.String(length=2_000), nullable=False),
        sa.Column("name", sa.String(length=500), nullable=False),
        sa.Column("qualified_name", sa.String(length=1_000), nullable=False),
        sa.Column("kind", sa.String(length=50), nullable=False),
        sa.Column("start_line", sa.Integer(), nullable=False),
        sa.Column("end_line", sa.Integer(), nullable=False),
        sa.Column("signature", sa.Text(), nullable=True),
        *_timestamps(),
        sa.ForeignKeyConstraint(["file_id"], ["source_files.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["snapshot_id"], ["repository_snapshots.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("snapshot_id", "symbol_key", name="uq_source_symbols_snapshot_key"),
    )
    op.create_index("ix_source_symbols_snapshot_name", "source_symbols", ["snapshot_id", "name"])
    op.create_table(
        "source_relationships",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("snapshot_id", sa.Uuid(), nullable=False),
        sa.Column("source_file_id", sa.Uuid(), nullable=False),
        sa.Column("target_file_id", sa.Uuid(), nullable=True),
        sa.Column("source_symbol_id", sa.Uuid(), nullable=True),
        sa.Column("target_symbol_id", sa.Uuid(), nullable=True),
        sa.Column("kind", sa.String(length=50), nullable=False),
        sa.Column("target_text", sa.String(length=2_000), nullable=False),
        sa.Column("evidence_line", sa.Integer(), nullable=False),
        *_timestamps(),
        sa.ForeignKeyConstraint(["snapshot_id"], ["repository_snapshots.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["source_file_id"], ["source_files.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["target_file_id"], ["source_files.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["source_symbol_id"], ["source_symbols.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["target_symbol_id"], ["source_symbols.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_source_relationships_snapshot_kind", "source_relationships", ["snapshot_id", "kind"]
    )
    op.create_index(
        "ix_source_relationships_target_file", "source_relationships", ["target_file_id"]
    )
    op.create_table(
        "evidence_chunks",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("snapshot_id", sa.Uuid(), nullable=False),
        sa.Column("file_id", sa.Uuid(), nullable=False),
        sa.Column("start_line", sa.Integer(), nullable=False),
        sa.Column("end_line", sa.Integer(), nullable=False),
        sa.Column("content_hash", sa.String(length=64), nullable=False),
        sa.Column("text", sa.Text(), nullable=False),
        *_timestamps(),
        sa.ForeignKeyConstraint(["snapshot_id"], ["repository_snapshots.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["file_id"], ["source_files.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("snapshot_id", "content_hash", name="uq_evidence_chunks_snapshot_hash"),
    )
    op.create_index("ix_evidence_chunks_file_lines", "evidence_chunks", ["file_id", "start_line"])


def downgrade() -> None:
    op.drop_index("ix_evidence_chunks_file_lines", table_name="evidence_chunks")
    op.drop_table("evidence_chunks")
    op.drop_index("ix_source_relationships_target_file", table_name="source_relationships")
    op.drop_index("ix_source_relationships_snapshot_kind", table_name="source_relationships")
    op.drop_table("source_relationships")
    op.drop_index("ix_source_symbols_snapshot_name", table_name="source_symbols")
    op.drop_table("source_symbols")
    op.drop_index("ix_source_files_snapshot_language", table_name="source_files")
    op.drop_table("source_files")
