"""conversion batches

Revision ID: 20260604_0004
Revises: 20260603_0003
Create Date: 2026-06-04
"""
from __future__ import annotations

from alembic import op
import sqlalchemy as sa

revision = "20260604_0004"
down_revision = "20260603_0003"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "conversion_batches",
        sa.Column("id", sa.String(), primary_key=True),
        sa.Column("user_id", sa.String(), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("status", sa.String(), nullable=False),
        sa.Column("target_format", sa.String(), nullable=False),
        sa.Column("settings_json", sa.JSON(), nullable=False),
        sa.Column("progress", sa.Float(), nullable=False),
        sa.Column("job_count", sa.Integer(), nullable=False),
        sa.Column("completed_count", sa.Integer(), nullable=False),
        sa.Column("failed_count", sa.Integer(), nullable=False),
        sa.Column("summary_json", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("finished_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.create_index("ix_conversion_batches_user_id", "conversion_batches", ["user_id"])
    op.create_index("ix_conversion_batches_status", "conversion_batches", ["status"])
    op.create_index("ix_conversion_batches_target_format", "conversion_batches", ["target_format"])
    op.create_index("ix_conversion_batches_expires_at", "conversion_batches", ["expires_at"])
    op.create_index("ix_conversion_batches_deleted_at", "conversion_batches", ["deleted_at"])

    op.add_column("conversion_jobs", sa.Column("batch_id", sa.String(), sa.ForeignKey("conversion_batches.id"), nullable=True))
    op.create_index("ix_conversion_jobs_batch_id", "conversion_jobs", ["batch_id"])


def downgrade() -> None:
    op.drop_index("ix_conversion_jobs_batch_id", table_name="conversion_jobs")
    op.drop_column("conversion_jobs", "batch_id")
    op.drop_table("conversion_batches")
