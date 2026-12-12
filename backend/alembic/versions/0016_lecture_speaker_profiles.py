"""Persist anonymous within-lecture speaker clusters without retaining audio.

Revision ID: 0016_lecture_speaker_profiles
Revises: 0015_lecture_transcript_source
"""

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import JSONB

revision = "0016_lecture_speaker_profiles"
down_revision = "0015_lecture_transcript_source"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("lecture_session", sa.Column("speaker_profiles", JSONB(), nullable=False, server_default="[]"))


def downgrade() -> None:
    op.drop_column("lecture_session", "speaker_profiles")
