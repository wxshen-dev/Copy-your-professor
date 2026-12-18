"""Separate generated teaching material from editable explanations and grades."""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import JSONB

revision = "0040_concept_study_guide"
down_revision = "0039_class_plan"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column("knowledge_point", sa.Column("study_guide", JSONB(), nullable=True))


def downgrade():
    op.drop_column("knowledge_point", "study_guide")
