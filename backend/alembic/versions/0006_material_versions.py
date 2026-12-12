"""Retain old source versions without listing them as current materials.

Revision ID: 0006_material_versions
Revises: 0005_canvas_html_material
"""

from alembic import op
import sqlalchemy as sa

revision = "0006_material_versions"
down_revision = "0005_canvas_html_material"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("material", sa.Column("is_current", sa.Boolean(), server_default=sa.true(), nullable=False))


def downgrade() -> None:
    op.drop_column("material", "is_current")
