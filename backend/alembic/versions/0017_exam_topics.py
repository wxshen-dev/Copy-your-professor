"""Manual exam settings and assessment-specific topic decisions.

Revision ID: 0017_exam_topics
Revises: 0016_lecture_speaker_profiles
"""

from alembic import op
import sqlalchemy as sa


revision = "0017_exam_topics"
down_revision = "0016_lecture_speaker_profiles"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.alter_column("assessment_event", "external_id", existing_type=sa.BigInteger(), nullable=True)
    op.add_column("assessment_event", sa.Column("kind", sa.String(20), nullable=False, server_default="assignment"))
    op.add_column("assessment_event", sa.Column("format_note", sa.Text()))
    op.add_column("assessment_event", sa.Column("allowed_aids", sa.Text()))
    op.add_column("assessment_event", sa.Column("scope_note", sa.Text()))
    op.add_column("assessment_event", sa.Column("rules_source", sa.Text()))
    op.create_check_constraint("assessment_kind_valid", "assessment_event", "kind IN ('exam','assignment')")
    op.create_table(
        "exam_topic",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("assessment_id", sa.Integer(), sa.ForeignKey("assessment_event.id"), nullable=False),
        sa.Column("concept_id", sa.Integer(), sa.ForeignKey("knowledge_point.id"), nullable=False),
        sa.Column("scope", sa.String(12), nullable=False, server_default="unknown"),
        sa.Column("importance", sa.String(12), nullable=False, server_default="unknown"),
        sa.Column("rationale", sa.Text()),
        sa.Column("source_passage_id", sa.Integer(), sa.ForeignKey("source_passage.id")),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.UniqueConstraint("assessment_id", "concept_id", name="uq_exam_topic_assessment_concept"),
        sa.CheckConstraint("scope IN ('unknown','in','out')", name="exam_topic_scope_valid"),
        sa.CheckConstraint("importance IN ('unknown','low','medium','high')", name="exam_topic_importance_valid"),
    )
    op.create_index("ix_exam_topic_assessment_scope", "exam_topic", ["assessment_id", "scope", "id"])
    op.create_table(
        "exam_topic_revision",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("topic_id", sa.Integer(), sa.ForeignKey("exam_topic.id"), nullable=False),
        sa.Column("old_scope", sa.String(12), nullable=False),
        sa.Column("new_scope", sa.String(12), nullable=False),
        sa.Column("old_importance", sa.String(12), nullable=False),
        sa.Column("new_importance", sa.String(12), nullable=False),
        sa.Column("reason", sa.Text(), nullable=False),
        sa.Column("source_passage_id", sa.Integer(), sa.ForeignKey("source_passage.id")),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )
    op.create_index("ix_exam_topic_revision_topic_created", "exam_topic_revision", ["topic_id", "created_at", "id"])


def downgrade() -> None:
    op.drop_index("ix_exam_topic_revision_topic_created", table_name="exam_topic_revision")
    op.drop_table("exam_topic_revision")
    op.drop_index("ix_exam_topic_assessment_scope", table_name="exam_topic")
    op.drop_table("exam_topic")
    op.drop_constraint("assessment_kind_valid", "assessment_event", type_="check")
    for name in ("rules_source", "scope_note", "allowed_aids", "format_note", "kind"):
        op.drop_column("assessment_event", name)
    op.alter_column("assessment_event", "external_id", existing_type=sa.BigInteger(), nullable=False)
