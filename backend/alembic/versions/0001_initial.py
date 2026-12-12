"""Initial local course and preference tables.

Revision ID: 0001_initial
Revises:
"""

from alembic import op
import sqlalchemy as sa


revision = "0001_initial"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "course",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("code", sa.String(40)),
        sa.Column("name", sa.String(200), nullable=False),
        sa.Column("instructor", sa.String(160)),
        sa.Column("term", sa.String(80)),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.CheckConstraint("char_length(trim(name)) > 0", name="course_name_nonempty"),
    )
    op.create_index("ix_course_created_id", "course", ["created_at", "id"])
    op.create_table(
        "local_setting",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("tutor_language", sa.String(20), server_default="zh", nullable=False),
        sa.Column("practice_language", sa.String(20), server_default="en", nullable=False),
        sa.Column("daily_budget_minutes", sa.Integer(), server_default="120", nullable=False),
        sa.Column("classroom_mode", sa.String(24), server_default="off", nullable=False),
        sa.CheckConstraint("id = 1", name="local_setting_single_row"),
    )


def downgrade() -> None:
    op.drop_table("local_setting")
    op.drop_index("ix_course_created_id", table_name="course")
    op.drop_table("course")

