"""converter module

Revision ID: 20260603_0003
Revises: 20260603_0002
Create Date: 2026-06-03
"""
from __future__ import annotations

from alembic import op
import sqlalchemy as sa

revision = "20260603_0003"
down_revision = "20260603_0002"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "converter_uploads",
        sa.Column("id", sa.String(), primary_key=True),
        sa.Column("user_id", sa.String(), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("original_name", sa.String(), nullable=False),
        sa.Column("safe_name", sa.String(), nullable=False),
        sa.Column("storage_key", sa.String(), nullable=False),
        sa.Column("mime_type", sa.String(), nullable=False),
        sa.Column("extension", sa.String(), nullable=False),
        sa.Column("detected_format", sa.String(), nullable=False),
        sa.Column("size_bytes", sa.Integer(), nullable=False),
        sa.Column("sha256", sa.String(), nullable=False),
        sa.Column("page_count", sa.Integer(), nullable=True),
        sa.Column("image_width", sa.Integer(), nullable=True),
        sa.Column("image_height", sa.Integer(), nullable=True),
        sa.Column("is_encrypted", sa.Boolean(), nullable=False),
        sa.Column("metadata_json", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.create_index("ix_converter_uploads_user_id", "converter_uploads", ["user_id"])
    op.create_index("ix_converter_uploads_extension", "converter_uploads", ["extension"])
    op.create_index("ix_converter_uploads_detected_format", "converter_uploads", ["detected_format"])
    op.create_index("ix_converter_uploads_sha256", "converter_uploads", ["sha256"])
    op.create_index("ix_converter_uploads_deleted_at", "converter_uploads", ["deleted_at"])

    op.create_table(
        "conversion_jobs",
        sa.Column("id", sa.String(), primary_key=True),
        sa.Column("user_id", sa.String(), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("status", sa.String(), nullable=False),
        sa.Column("stage", sa.String(), nullable=False),
        sa.Column("source_upload_id", sa.String(), sa.ForeignKey("converter_uploads.id"), nullable=False),
        sa.Column("source_format", sa.String(), nullable=False),
        sa.Column("target_format", sa.String(), nullable=False),
        sa.Column("settings_json", sa.JSON(), nullable=False),
        sa.Column("engine_plan_json", sa.JSON(), nullable=False),
        sa.Column("progress", sa.Float(), nullable=False),
        sa.Column("quality_warnings_json", sa.JSON(), nullable=False),
        sa.Column("error_code", sa.String(), nullable=True),
        sa.Column("error_message", sa.Text(), nullable=True),
        sa.Column("retry_of_job_id", sa.String(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("finished_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_conversion_jobs_user_id", "conversion_jobs", ["user_id"])
    op.create_index("ix_conversion_jobs_status", "conversion_jobs", ["status"])
    op.create_index("ix_conversion_jobs_source_upload_id", "conversion_jobs", ["source_upload_id"])
    op.create_index("ix_conversion_jobs_source_format", "conversion_jobs", ["source_format"])
    op.create_index("ix_conversion_jobs_target_format", "conversion_jobs", ["target_format"])
    op.create_index("ix_conversion_jobs_retry_of_job_id", "conversion_jobs", ["retry_of_job_id"])

    op.create_table(
        "converted_files",
        sa.Column("id", sa.String(), primary_key=True),
        sa.Column("job_id", sa.String(), sa.ForeignKey("conversion_jobs.id"), nullable=False),
        sa.Column("storage_key", sa.String(), nullable=False),
        sa.Column("file_name", sa.String(), nullable=False),
        sa.Column("mime_type", sa.String(), nullable=False),
        sa.Column("extension", sa.String(), nullable=False),
        sa.Column("size_bytes", sa.Integer(), nullable=False),
        sa.Column("checksum", sa.String(), nullable=False),
        sa.Column("download_count", sa.Integer(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.create_index("ix_converted_files_job_id", "converted_files", ["job_id"])
    op.create_index("ix_converted_files_extension", "converted_files", ["extension"])
    op.create_index("ix_converted_files_expires_at", "converted_files", ["expires_at"])
    op.create_index("ix_converted_files_deleted_at", "converted_files", ["deleted_at"])


def downgrade() -> None:
    op.drop_table("converted_files")
    op.drop_table("conversion_jobs")
    op.drop_table("converter_uploads")
