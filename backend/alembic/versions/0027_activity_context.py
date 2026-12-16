"""Separate course instructions, grading setup and linked Canvas activities."""
from alembic import op
import sqlalchemy as sa

revision = "0027_activity_context"
down_revision = "0026_canvas_monitor"
branch_labels = None
depends_on = None

fields = {
    "activity_kind": sa.String(24),
    "submission_rule": sa.String(24),
    "grading_type": sa.String(32),
    "grade_recorded": sa.Boolean(),
    "grading_note": sa.String(24),
    "instruction_excerpt": sa.String(240),
    "related_canvas_id": sa.BigInteger(),
}


def upgrade():
    for name, kind in fields.items():
        op.add_column("assessment_event", sa.Column(name, kind))


def downgrade():
    for name in fields:
        op.drop_column("assessment_event", name)
