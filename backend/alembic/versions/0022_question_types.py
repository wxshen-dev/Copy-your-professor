"""Allow manually authored source-linked recall, comparison and case questions.

Revision ID: 0022_question_types
Revises: 0021_question_timestamp
"""

from alembic import op
import sqlalchemy as sa

revision = "0022_question_types"
down_revision = "0021_question_timestamp"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.alter_column("practice_question", "route_id", existing_type=sa.Integer(), nullable=True)
    op.add_column("practice_question", sa.Column("question_type", sa.String(16), nullable=False, server_default="route"))
    op.create_check_constraint("practice_question_type_valid", "practice_question",
                               "question_type IN ('recall','comparison','case','route')")


def downgrade() -> None:
    op.drop_constraint("practice_question_type_valid", "practice_question", type_="check")
    op.drop_column("practice_question", "question_type")
    op.alter_column("practice_question", "route_id", existing_type=sa.Integer(), nullable=False)
