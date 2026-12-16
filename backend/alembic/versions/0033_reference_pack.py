"""Persist one reference pack per assignment material version."""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import JSONB

revision = "0033_reference_pack"
down_revision = "0032_page_assets"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "reference_pack",
        sa.Column(
            "material_id", sa.Integer, sa.ForeignKey("material.id", ondelete="CASCADE"), primary_key=True
        ),
        sa.Column("result", JSONB, nullable=False),
    )


def downgrade():
    op.drop_table("reference_pack")
