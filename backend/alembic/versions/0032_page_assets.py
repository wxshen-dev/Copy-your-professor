"""Keep confirmed page artwork out of the default Materials inventory."""

import sqlalchemy as sa
from alembic import op

revision = "0032_page_assets"
down_revision = "0031_syllabus_group"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column(
        "course_category",
        sa.Column("page_assets", sa.Boolean(), nullable=False, server_default=sa.false()),
    )


def downgrade():
    op.drop_column("course_category", "page_assets")
