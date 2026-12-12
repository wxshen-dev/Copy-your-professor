"""Optional source-grounded study fields for a concept inspector.

Revision ID: 0012_concept_learning_fields
Revises: 0011_relation_evidence
"""

from alembic import op
import sqlalchemy as sa

revision = "0012_concept_learning_fields"
down_revision = "0011_relation_evidence"
branch_labels = None
depends_on = None


def upgrade() -> None:
    for name in ("what_text", "why_text", "example_text", "english_text", "traps_text"):
        op.add_column("knowledge_point", sa.Column(name, sa.Text()))


def downgrade() -> None:
    for name in ("traps_text", "english_text", "example_text", "why_text", "what_text"):
        op.drop_column("knowledge_point", name)
