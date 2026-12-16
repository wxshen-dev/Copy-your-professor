"""Persist source-linked mock exam question and answer snapshots.

Revision ID: 0024_mock_exam_run
Revises: 0023_assignment_workspace
"""

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import JSONB

revision = "0024_mock_exam_run"
down_revision = "0023_assignment_workspace"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "mock_exam_run",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("course_id", sa.Integer(), sa.ForeignKey("course.id"), nullable=False),
        sa.Column("assessment_id", sa.Integer(), sa.ForeignKey("assessment_event.id"), nullable=False),
        sa.Column("status", sa.String(16), nullable=False, server_default="in_progress"),
        sa.Column("rules_note", sa.Text(), nullable=False),
        sa.Column("questions", JSONB(), nullable=False),
        sa.Column("answers", JSONB(), nullable=False, server_default=sa.text("'{}'::jsonb")),
        sa.Column("question_count", sa.Integer(), nullable=False),
        sa.Column("answered_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("submitted_at", sa.DateTime(timezone=True)),
        sa.CheckConstraint("status IN ('in_progress','submitted')", name="mock_exam_status_valid"),
    )
    op.create_index("ix_mock_exam_assessment_created", "mock_exam_run", ["assessment_id", "created_at", "id"])


def downgrade() -> None:
    op.drop_index("ix_mock_exam_assessment_created", table_name="mock_exam_run")
    op.drop_table("mock_exam_run")
