"""Index recent completed study tasks.

Revision ID: 0003_recent_task_index
Revises: 0002_learning_slice
"""

from alembic import op

revision = "0003_recent_task_index"
down_revision = "0002_learning_slice"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_index("ix_task_status_completed", "study_task", ["status", "completed_at", "id"])


def downgrade() -> None:
    op.drop_index("ix_task_status_completed", table_name="study_task")
