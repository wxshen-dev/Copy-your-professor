"""Permit discussion with pasted content and no audio permission."""
from alembic import op

revision = "0036_no_microphone"
down_revision = "0035_study_context"
branch_labels = None
depends_on = None


def upgrade():
    op.drop_constraint("lecture_origin_valid", "lecture_session", type_="check")
    op.create_check_constraint("lecture_origin_valid", "lecture_session",
                               "origin IN ('microphone','fixture','manual')")


def downgrade():
    op.drop_constraint("lecture_origin_valid", "lecture_session", type_="check")
    op.create_check_constraint("lecture_origin_valid", "lecture_session",
                               "origin IN ('microphone','fixture')")
