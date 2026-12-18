"""Keep alternate map labels and per-concept explanations separate from editable originals."""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import JSONB

revision = "0038_map_languages"
down_revision = "0037_slide_text"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column("course", sa.Column("map_labels", JSONB()))
    op.add_column("knowledge_point", sa.Column("study_translations", JSONB()))


def downgrade():
    op.drop_column("knowledge_point", "study_translations")
    op.drop_column("course", "map_labels")
