"""Persist route practice questions and post-submission self-checks.

Revision ID: 0020_practice_questions
Revises: 0019_assessment_origin
"""

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "0020_practice_questions"
down_revision = "0019_assessment_origin"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "practice_question",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("course_id", sa.Integer(), sa.ForeignKey("course.id"), nullable=False),
        sa.Column("route_id", sa.Integer(), sa.ForeignKey("reasoning_route.id"), nullable=False),
        sa.Column("title", sa.String(240), nullable=False),
        sa.Column("prompt", sa.Text(), nullable=False),
        sa.Column("rubric", postgresql.JSONB(), nullable=False),
        sa.Column("provenance", sa.String(24), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.UniqueConstraint("course_id", "route_id", name="uq_question_course_route"),
    )
    op.create_index("ix_practice_question_course_created", "practice_question", ["course_id", "created_at", "id"])
    op.add_column("practice_attempt", sa.Column("question_id", sa.Integer(), sa.ForeignKey("practice_question.id")))
    op.add_column("practice_attempt", sa.Column("rubric_snapshot", postgresql.JSONB()))
    op.add_column("practice_attempt", sa.Column("checked_steps", postgresql.JSONB()))
    op.add_column("practice_attempt", sa.Column("mistake_note", sa.Text()))
    op.add_column("practice_attempt", sa.Column("reviewed_at", sa.DateTime(timezone=True)))
    op.create_index("ix_practice_attempt_question_created", "practice_attempt", ["question_id", "created_at", "id"])


def downgrade() -> None:
    op.drop_index("ix_practice_attempt_question_created", table_name="practice_attempt")
    for column in ("reviewed_at", "mistake_note", "checked_steps", "rubric_snapshot", "question_id"):
        op.drop_column("practice_attempt", column)
    op.drop_index("ix_practice_question_course_created", table_name="practice_question")
    op.drop_table("practice_question")
