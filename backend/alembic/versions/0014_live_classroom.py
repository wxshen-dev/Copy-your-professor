"""Persist authorized classroom sessions, finalized transcript, and questions.

Revision ID: 0014_live_classroom
Revises: 0013_concept_explanation_parts
"""

from alembic import op
import sqlalchemy as sa

revision = "0014_live_classroom"
down_revision = "0013_concept_explanation_parts"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table("lecture_session",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("course_id", sa.Integer(), sa.ForeignKey("course.id"), nullable=False),
        sa.Column("status", sa.String(12), nullable=False),
        sa.Column("mode", sa.String(24), nullable=False),
        sa.Column("provider", sa.String(20)),
        sa.Column("origin", sa.String(20), nullable=False),
        sa.Column("permission_confirmed", sa.Boolean(), nullable=False),
        sa.Column("started_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("paused_at", sa.DateTime(timezone=True)),
        sa.Column("paused_total_ms", sa.Integer(), server_default="0", nullable=False),
        sa.Column("ended_at", sa.DateTime(timezone=True)),
        sa.Column("duration_ms", sa.Integer()),
        sa.CheckConstraint("status IN ('running','paused','ended')", name="lecture_status_valid"),
        sa.CheckConstraint("mode IN ('captions_only','discussion_support')", name="lecture_mode_valid"),
        sa.CheckConstraint("origin IN ('microphone','fixture')", name="lecture_origin_valid"),
    )
    op.create_index("ix_lecture_course_started", "lecture_session", ["course_id", "started_at", "id"])
    op.create_table("transcript_segment",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("lecture_id", sa.Integer(), sa.ForeignKey("lecture_session.id"), nullable=False),
        sa.Column("sequence", sa.Integer(), nullable=False),
        sa.Column("start_ms", sa.Integer(), nullable=False),
        sa.Column("end_ms", sa.Integer(), nullable=False),
        sa.Column("text", sa.Text(), nullable=False),
        sa.Column("speaker", sa.String(160)),
        sa.Column("source_kind", sa.String(20), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.UniqueConstraint("lecture_id", "sequence", name="uq_transcript_lecture_sequence"),
        sa.CheckConstraint("start_ms >= 0 AND end_ms > start_ms", name="transcript_time_valid"),
    )
    op.create_index("ix_transcript_lecture_start", "transcript_segment", ["lecture_id", "start_ms", "id"])
    op.create_table("discussion_question",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("lecture_id", sa.Integer(), sa.ForeignKey("lecture_session.id"), nullable=False),
        sa.Column("segment_id", sa.Integer(), sa.ForeignKey("transcript_segment.id"), nullable=False),
        sa.Column("question_text", sa.Text(), nullable=False),
        sa.Column("status", sa.String(24), nullable=False),
        sa.Column("answer_en", sa.Text()),
        sa.Column("explanation_zh", sa.Text()),
        sa.Column("evidence_status", sa.String(40)),
        sa.Column("error", sa.Text()),
        sa.Column("pinned", sa.Boolean(), server_default=sa.false(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.UniqueConstraint("segment_id", name="uq_question_segment"),
    )
    op.create_index("ix_question_lecture_created", "discussion_question", ["lecture_id", "created_at", "id"])


def downgrade() -> None:
    op.drop_table("discussion_question")
    op.drop_table("transcript_segment")
    op.drop_table("lecture_session")
