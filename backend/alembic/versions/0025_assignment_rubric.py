"""Keep a local rubric transcription separate from Canvas rubric data.

Revision ID: 0025_assignment_rubric
Revises: 0024_mock_exam_run
"""

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import JSONB

revision = "0025_assignment_rubric"
down_revision = "0024_mock_exam_run"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("assessment_event", sa.Column("rubric_text", sa.Text()))
    op.add_column("assessment_event", sa.Column("canvas_rubric", JSONB()))


def downgrade() -> None:
    op.drop_column("assessment_event", "canvas_rubric")
    op.drop_column("assessment_event", "rubric_text")
