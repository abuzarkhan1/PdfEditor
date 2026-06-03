"""converter hardening

Revision ID: 20260604_0005
Revises: 20260604_0004
Create Date: 2026-06-04
"""
from __future__ import annotations

from alembic import op
import sqlalchemy as sa
from sqlalchemy import inspect

revision = "20260604_0005"
down_revision = "20260604_0004"
branch_labels = None
depends_on = None


def upgrade() -> None:
    bind = op.get_bind()
    inspector = inspect(bind)

    if not _has_column(inspector, "conversion_jobs", "deleted_at"):
        op.add_column("conversion_jobs", sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True))
    _create_index(inspector, "ix_conversion_jobs_deleted_at", "conversion_jobs", ["deleted_at"])

    if not inspector.has_table("conversion_previews"):
        op.create_table(
            "conversion_previews",
            sa.Column("id", sa.String(), primary_key=True),
            sa.Column("upload_id", sa.String(), sa.ForeignKey("converter_uploads.id"), nullable=False),
            sa.Column("user_id", sa.String(), sa.ForeignKey("users.id"), nullable=False),
            sa.Column("preview_type", sa.String(), nullable=False),
            sa.Column("title", sa.String(), nullable=False),
            sa.Column("mime_type", sa.String(), nullable=False),
            sa.Column("payload_json", sa.JSON(), nullable=False),
            sa.Column("truncated", sa.Boolean(), nullable=False),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),
        )
        inspector = inspect(bind)
    _create_index(inspector, "ix_conversion_previews_upload_id", "conversion_previews", ["upload_id"])
    _create_index(inspector, "ix_conversion_previews_user_id", "conversion_previews", ["user_id"])
    _create_index(inspector, "ix_conversion_previews_expires_at", "conversion_previews", ["expires_at"])
    _create_index(inspector, "ix_conversion_previews_deleted_at", "conversion_previews", ["deleted_at"])

    if not inspector.has_table("subscription_limits"):
        op.create_table(
            "subscription_limits",
            sa.Column("id", sa.String(), primary_key=True),
            sa.Column("plan", sa.String(), nullable=False, unique=True),
            sa.Column("max_file_size_mb", sa.Integer(), nullable=False),
            sa.Column("max_batch_files", sa.Integer(), nullable=False),
            sa.Column("daily_uploads", sa.Integer(), nullable=False),
            sa.Column("daily_conversions", sa.Integer(), nullable=False),
            sa.Column("daily_ocr_pages", sa.Integer(), nullable=False),
            sa.Column("retention_hours", sa.Integer(), nullable=False),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        )
        inspector = inspect(bind)
    _create_index(inspector, "ix_subscription_limits_plan", "subscription_limits", ["plan"], unique=True)

    if not inspector.has_table("usage_records"):
        op.create_table(
            "usage_records",
            sa.Column("id", sa.String(), primary_key=True),
            sa.Column("user_id", sa.String(), sa.ForeignKey("users.id"), nullable=False),
            sa.Column("plan", sa.String(), nullable=False),
            sa.Column("action", sa.String(), nullable=False),
            sa.Column("quantity", sa.Integer(), nullable=False),
            sa.Column("metadata_json", sa.JSON(), nullable=False),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        )
        inspector = inspect(bind)
    _create_index(inspector, "ix_usage_records_user_id", "usage_records", ["user_id"])
    _create_index(inspector, "ix_usage_records_plan", "usage_records", ["plan"])
    _create_index(inspector, "ix_usage_records_action", "usage_records", ["action"])
    _create_index(inspector, "ix_usage_records_created_at", "usage_records", ["created_at"])

    if not inspector.has_table("file_deletion_logs"):
        op.create_table(
            "file_deletion_logs",
            sa.Column("id", sa.String(), primary_key=True),
            sa.Column("user_id", sa.String(), sa.ForeignKey("users.id"), nullable=True),
            sa.Column("resource_type", sa.String(), nullable=False),
            sa.Column("resource_id", sa.String(), nullable=False),
            sa.Column("storage_key", sa.String(), nullable=True),
            sa.Column("status", sa.String(), nullable=False),
            sa.Column("error_message", sa.Text(), nullable=True),
            sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=False),
        )
        inspector = inspect(bind)
    _create_index(inspector, "ix_file_deletion_logs_user_id", "file_deletion_logs", ["user_id"])
    _create_index(inspector, "ix_file_deletion_logs_resource_type", "file_deletion_logs", ["resource_type"])
    _create_index(inspector, "ix_file_deletion_logs_resource_id", "file_deletion_logs", ["resource_id"])
    _create_index(inspector, "ix_file_deletion_logs_status", "file_deletion_logs", ["status"])
    _create_index(inspector, "ix_file_deletion_logs_deleted_at", "file_deletion_logs", ["deleted_at"])


def downgrade() -> None:
    op.drop_index("ix_file_deletion_logs_deleted_at", table_name="file_deletion_logs")
    op.drop_index("ix_file_deletion_logs_status", table_name="file_deletion_logs")
    op.drop_index("ix_file_deletion_logs_resource_id", table_name="file_deletion_logs")
    op.drop_index("ix_file_deletion_logs_resource_type", table_name="file_deletion_logs")
    op.drop_index("ix_file_deletion_logs_user_id", table_name="file_deletion_logs")
    op.drop_table("file_deletion_logs")

    op.drop_index("ix_usage_records_created_at", table_name="usage_records")
    op.drop_index("ix_usage_records_action", table_name="usage_records")
    op.drop_index("ix_usage_records_plan", table_name="usage_records")
    op.drop_index("ix_usage_records_user_id", table_name="usage_records")
    op.drop_table("usage_records")

    op.drop_index("ix_subscription_limits_plan", table_name="subscription_limits")
    op.drop_table("subscription_limits")

    op.drop_index("ix_conversion_previews_deleted_at", table_name="conversion_previews")
    op.drop_index("ix_conversion_previews_expires_at", table_name="conversion_previews")
    op.drop_index("ix_conversion_previews_user_id", table_name="conversion_previews")
    op.drop_index("ix_conversion_previews_upload_id", table_name="conversion_previews")
    op.drop_table("conversion_previews")

    op.drop_index("ix_conversion_jobs_deleted_at", table_name="conversion_jobs")
    op.drop_column("conversion_jobs", "deleted_at")


def _has_column(inspector, table_name: str, column_name: str) -> bool:
    return inspector.has_table(table_name) and any(column["name"] == column_name for column in inspector.get_columns(table_name))


def _create_index(inspector, name: str, table_name: str, columns: list[str], unique: bool = False) -> None:
    if not inspector.has_table(table_name):
        return
    if any(index["name"] == name for index in inspector.get_indexes(table_name)):
        return
    op.create_index(name, table_name, columns, unique=unique)
