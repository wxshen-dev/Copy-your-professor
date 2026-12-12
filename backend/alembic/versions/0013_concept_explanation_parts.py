"""Structured source-derived explanations for concept inspectors.

Revision ID: 0013_concept_explanation_parts
Revises: 0012_concept_learning_fields
"""

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import JSONB

revision = "0013_concept_explanation_parts"
down_revision = "0012_concept_learning_fields"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("knowledge_point", sa.Column("why_matters", sa.Text()))
    op.add_column("knowledge_point", sa.Column("explanation_parts", JSONB()))


def downgrade() -> None:
    op.drop_column("knowledge_point", "explanation_parts")
    op.drop_column("knowledge_point", "why_matters")
