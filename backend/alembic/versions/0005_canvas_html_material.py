"""Allow preserving Canvas HTML originals as local materials.

Revision ID: 0005_canvas_html_material
Revises: 0004_canvas_metadata
"""

from alembic import op
import sqlalchemy as sa

revision = "0005_canvas_html_material"
down_revision = "0004_canvas_metadata"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.drop_constraint("material_source_kind_valid", "material", type_="check")
    op.create_check_constraint("material_source_kind_valid", "material", "source_kind IN ('manual_text', 'uploaded_text', 'pdf', 'canvas_html')")


def downgrade() -> None:
    op.drop_constraint("material_source_kind_valid", "material", type_="check")
    op.create_check_constraint("material_source_kind_valid", "material", "source_kind IN ('manual_text', 'uploaded_text', 'pdf')")
