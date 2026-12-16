"""Keep Canvas assignments and quizzes distinct when external IDs collide.

Revision ID: 0019_assessment_origin
Revises: 0018_study_plans
"""

from alembic import op
import sqlalchemy as sa


revision = "0019_assessment_origin"
down_revision = "0018_study_plans"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("assessment_event", sa.Column("origin", sa.String(24), nullable=False, server_default="manual"))
    op.execute("UPDATE assessment_event SET origin='canvas_assignment' WHERE external_id IS NOT NULL")
    op.create_check_constraint("assessment_origin_valid", "assessment_event",
                               "origin IN ('manual','canvas_assignment','canvas_quiz')")
    op.drop_constraint("uq_assessment_course_external", "assessment_event", type_="unique")
    op.create_unique_constraint("uq_assessment_course_origin_external", "assessment_event",
                                ["course_id", "origin", "external_id"])


def downgrade() -> None:
    op.drop_constraint("uq_assessment_course_origin_external", "assessment_event", type_="unique")
    op.create_unique_constraint("uq_assessment_course_external", "assessment_event", ["course_id", "external_id"])
    op.drop_constraint("assessment_origin_valid", "assessment_event", type_="check")
    op.drop_column("assessment_event", "origin")
