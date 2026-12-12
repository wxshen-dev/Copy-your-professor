"""Keep individually reviewed transcript excerpts as distinct source material.

Revision ID: 0015_lecture_transcript_source
Revises: 0014_live_classroom
"""

from alembic import op
import sqlalchemy as sa

revision = "0015_lecture_transcript_source"
down_revision = "0014_live_classroom"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.drop_constraint("material_source_kind_valid", "material", type_="check")
    op.create_check_constraint("material_source_kind_valid", "material",
                               "source_kind IN ('manual_text', 'uploaded_text', 'pdf', 'canvas_html', 'lecture_transcript')")
    op.create_index("uq_material_storage_path", "material", ["storage_path"], unique=True)


def downgrade() -> None:
    op.drop_index("uq_material_storage_path", table_name="material")
    op.drop_constraint("material_source_kind_valid", "material", type_="check")
    op.create_check_constraint("material_source_kind_valid", "material",
                               "source_kind IN ('manual_text', 'uploaded_text', 'pdf', 'canvas_html')")
