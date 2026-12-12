"""Human review queue for source-linked candidate course changes.

Revision ID: 0010_candidate_review
Revises: 0009_lens_evidence
"""

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import JSONB

revision = "0010_candidate_review"
down_revision = "0009_lens_evidence"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "candidate_change",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("course_id", sa.Integer(), sa.ForeignKey("course.id"), nullable=False),
        sa.Column("passage_id", sa.Integer(), sa.ForeignKey("source_passage.id"), nullable=False),
        sa.Column("kind", sa.String(16), nullable=False),
        sa.Column("status", sa.String(16), server_default="pending", nullable=False),
        sa.Column("proposal", JSONB(), nullable=False),
        sa.Column("accepted_id", sa.Integer()),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("reviewed_at", sa.DateTime(timezone=True)),
        sa.CheckConstraint("kind IN ('concept','relation','signal')", name="candidate_kind_valid"),
        sa.CheckConstraint("status IN ('pending','accepted','rejected')", name="candidate_status_valid"),
    )
    op.create_index("ix_candidate_course_status_created", "candidate_change", ["course_id", "status", "created_at", "id"])
    op.create_index("ix_candidate_passage", "candidate_change", ["passage_id"])


def downgrade() -> None:
    op.drop_index("ix_candidate_passage", table_name="candidate_change")
    op.drop_index("ix_candidate_course_status_created", table_name="candidate_change")
    op.drop_table("candidate_change")
