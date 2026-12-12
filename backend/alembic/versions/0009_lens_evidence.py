"""Evidence records and course-specific professor signals.

Revision ID: 0009_lens_evidence
Revises: 0008_graph_foundation
"""

from alembic import op
import sqlalchemy as sa

revision = "0009_lens_evidence"
down_revision = "0008_graph_foundation"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "evidence_record",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("course_id", sa.Integer(), sa.ForeignKey("course.id"), nullable=False),
        sa.Column("passage_id", sa.Integer(), sa.ForeignKey("source_passage.id"), nullable=False),
        sa.Column("claim_text", sa.Text(), nullable=False),
        sa.Column("claim_kind", sa.String(32), nullable=False),
        sa.Column("speaker", sa.String(160)),
        sa.Column("verification", sa.String(24), server_default="unverified", nullable=False),
        sa.Column("source_note", sa.String(400)),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.CheckConstraint("claim_kind IN ('rubric','instructor_statement','source_excerpt','reference_analysis','student_note')", name="evidence_kind_valid"),
        sa.CheckConstraint("verification IN ('unverified','verified','conflicted')", name="evidence_verification_valid"),
        sa.CheckConstraint("char_length(trim(claim_text)) > 0", name="evidence_claim_nonempty"),
    )
    op.create_index("ix_evidence_course_created", "evidence_record", ["course_id", "created_at", "id"])
    op.create_index("ix_evidence_passage", "evidence_record", ["passage_id"])
    op.create_table(
        "professor_signal",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("course_id", sa.Integer(), sa.ForeignKey("course.id"), nullable=False),
        sa.Column("concept_id", sa.Integer(), sa.ForeignKey("knowledge_point.id"), nullable=False),
        sa.Column("evidence_id", sa.Integer(), sa.ForeignKey("evidence_record.id"), nullable=False),
        sa.Column("signal_type", sa.String(32), nullable=False),
        sa.Column("title", sa.String(240), nullable=False),
        sa.Column("rationale", sa.Text(), nullable=False),
        sa.Column("evidence_level", sa.String(3), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.CheckConstraint("signal_type IN ('exam_related','lecture_emphasis','reading_based','reasoning_pattern','answer_expectation')", name="signal_type_valid"),
        sa.CheckConstraint("evidence_level IN ('E0','E1','E2','E3')", name="signal_level_valid"),
        sa.CheckConstraint("char_length(trim(title)) > 0", name="signal_title_nonempty"),
    )
    op.create_index("ix_signal_course_level", "professor_signal", ["course_id", "evidence_level", "id"])
    op.create_index("ix_signal_evidence", "professor_signal", ["evidence_id"])
    op.create_index("ix_signal_concept", "professor_signal", ["concept_id"])


def downgrade() -> None:
    op.drop_index("ix_signal_concept", table_name="professor_signal")
    op.drop_index("ix_signal_evidence", table_name="professor_signal")
    op.drop_index("ix_signal_course_level", table_name="professor_signal")
    op.drop_table("professor_signal")
    op.drop_index("ix_evidence_passage", table_name="evidence_record")
    op.drop_index("ix_evidence_course_created", table_name="evidence_record")
    op.drop_table("evidence_record")
