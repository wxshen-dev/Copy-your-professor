"""Persist assignment instructions, policy, source selection and manual versions.

Revision ID: 0023_assignment_workspace
Revises: 0022_question_types
"""

from alembic import op
import sqlalchemy as sa

revision = "0023_assignment_workspace"
down_revision = "0022_question_types"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("assessment_event", sa.Column("prompt_text", sa.Text()))
    op.add_column("assessment_event", sa.Column("ai_policy", sa.String(16), nullable=False, server_default="unknown"))
    op.add_column("assessment_event", sa.Column("ai_policy_note", sa.Text()))
    op.create_check_constraint("assessment_ai_policy_valid", "assessment_event",
                               "ai_policy IN ('unknown','allowed','limited','prohibited')")
    op.create_table("assignment_requirement",
                    sa.Column("id", sa.Integer(), primary_key=True),
                    sa.Column("assignment_id", sa.Integer(), sa.ForeignKey("assessment_event.id"), nullable=False),
                    sa.Column("position", sa.Integer(), nullable=False),
                    sa.Column("text", sa.Text(), nullable=False),
                    sa.UniqueConstraint("assignment_id", "position", name="uq_assignment_requirement_position"))
    op.create_table("assignment_source",
                    sa.Column("assignment_id", sa.Integer(), sa.ForeignKey("assessment_event.id"), primary_key=True),
                    sa.Column("passage_id", sa.Integer(), sa.ForeignKey("source_passage.id"), primary_key=True))
    op.create_index("ix_assignment_source_passage", "assignment_source", ["passage_id"])
    op.create_table("assignment_draft_version",
                    sa.Column("id", sa.Integer(), primary_key=True),
                    sa.Column("assignment_id", sa.Integer(), sa.ForeignKey("assessment_event.id"), nullable=False),
                    sa.Column("version", sa.Integer(), nullable=False),
                    sa.Column("content", sa.Text(), nullable=False),
                    sa.Column("origin", sa.String(16), nullable=False, server_default="student"),
                    sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
                    sa.UniqueConstraint("assignment_id", "version", name="uq_assignment_draft_version"))


def downgrade() -> None:
    op.drop_table("assignment_draft_version")
    op.drop_index("ix_assignment_source_passage", table_name="assignment_source")
    op.drop_table("assignment_source")
    op.drop_table("assignment_requirement")
    op.drop_constraint("assessment_ai_policy_valid", "assessment_event", type_="check")
    op.drop_column("assessment_event", "ai_policy_note")
    op.drop_column("assessment_event", "ai_policy")
    op.drop_column("assessment_event", "prompt_text")
