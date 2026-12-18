"""Retain visible slide text separately from classroom speech and AI advice."""
from alembic import op
import sqlalchemy as sa

revision = "0037_slide_text"
down_revision = "0036_no_microphone"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column("discussion_question", sa.Column("slide_text", sa.Text(), nullable=True))


def downgrade():
    op.drop_column("discussion_question", "slide_text")
