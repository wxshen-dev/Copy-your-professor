"""Bounded study plans with persistent item state.

Revision ID: 0018_study_plans
Revises: 0017_exam_topics
"""

from alembic import op
import sqlalchemy as sa


revision = "0018_study_plans"
down_revision = "0017_exam_topics"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "study_plan",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("assessment_id", sa.Integer(), sa.ForeignKey("assessment_event.id"), nullable=False),
        sa.Column("budget_minutes", sa.Integer(), nullable=False),
        sa.Column("active", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.CheckConstraint("budget_minutes BETWEEN 15 AND 1440", name="study_plan_budget_valid"),
    )
    op.create_index("uq_study_plan_active_assessment", "study_plan", ["assessment_id"], unique=True, postgresql_where=sa.text("active"))
    op.create_table(
        "study_plan_item",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("plan_id", sa.Integer(), sa.ForeignKey("study_plan.id"), nullable=False),
        sa.Column("concept_id", sa.Integer(), sa.ForeignKey("knowledge_point.id"), nullable=False),
        sa.Column("position", sa.Integer(), nullable=False),
        sa.Column("task_kind", sa.String(20), nullable=False),
        sa.Column("estimated_minutes", sa.Integer(), nullable=False),
        sa.Column("reason", sa.Text(), nullable=False),
        sa.Column("status", sa.String(12), nullable=False, server_default="pending"),
        sa.Column("updated_at", sa.DateTime(timezone=True)),
        sa.CheckConstraint("task_kind IN ('confirm_scope','diagnostic','review')", name="study_plan_item_kind_valid"),
        sa.CheckConstraint("status IN ('pending','completed','skipped')", name="study_plan_item_status_valid"),
        sa.CheckConstraint("estimated_minutes BETWEEN 1 AND 1440", name="study_plan_item_minutes_valid"),
        sa.UniqueConstraint("plan_id", "position", name="uq_study_plan_item_position"),
    )
    op.create_index("ix_study_plan_item_plan_status", "study_plan_item", ["plan_id", "status", "position"])


def downgrade() -> None:
    op.drop_index("ix_study_plan_item_plan_status", table_name="study_plan_item")
    op.drop_table("study_plan_item")
    op.drop_index("uq_study_plan_active_assessment", table_name="study_plan")
    op.drop_table("study_plan")
