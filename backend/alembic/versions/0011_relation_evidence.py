"""Explicit evidence anchors for graph relationships.

Revision ID: 0011_relation_evidence
Revises: 0010_candidate_review
"""

from alembic import op
import sqlalchemy as sa

revision = "0011_relation_evidence"
down_revision = "0010_candidate_review"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "relation_evidence",
        sa.Column("relation_id", sa.Integer(), sa.ForeignKey("knowledge_relation.id"), primary_key=True),
        sa.Column("evidence_id", sa.Integer(), sa.ForeignKey("evidence_record.id"), primary_key=True),
        sa.Column("course_id", sa.Integer(), sa.ForeignKey("course.id"), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_index("ix_relation_evidence_course_relation", "relation_evidence", ["course_id", "relation_id"])
    op.create_index("ix_relation_evidence_evidence", "relation_evidence", ["evidence_id"])


def downgrade() -> None:
    op.drop_index("ix_relation_evidence_evidence", table_name="relation_evidence")
    op.drop_index("ix_relation_evidence_course_relation", table_name="relation_evidence")
    op.drop_table("relation_evidence")
