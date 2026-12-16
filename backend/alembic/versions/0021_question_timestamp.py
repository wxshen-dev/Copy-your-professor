"""Align practice question timestamps with the ORM contract.

Revision ID: 0021_question_timestamp
Revises: 0020_practice_questions
"""

from alembic import op
import sqlalchemy as sa

revision = "0021_question_timestamp"
down_revision = "0020_practice_questions"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.alter_column("practice_question", "created_at", existing_type=sa.DateTime(timezone=True), nullable=False)


def downgrade() -> None:
    op.alter_column("practice_question", "created_at", existing_type=sa.DateTime(timezone=True), nullable=True)
