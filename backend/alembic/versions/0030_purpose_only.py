"""Save a broad purpose without creating a redundant course category."""

import sqlalchemy as sa
from alembic import op

revision = "0030_purpose_only"
down_revision = "0029_purpose_families"
branch_labels = None
depends_on = None


def upgrade():
    for table, column in (
        ("material_category", "family_only"),
        ("classification_suggestion", "previous_family"),
    ):
        op.add_column(table, sa.Column(column, sa.String(16)))
        op.create_check_constraint(
            f"ck_{table}_{column}",
            table,
            f"{column} IN ('assignments','exams','reading','class','updates','info')",
        )
    op.create_check_constraint(
        "ck_material_category_target", "material_category", "family_only IS NULL OR category_id IS NULL"
    )


def downgrade():
    op.drop_column("classification_suggestion", "previous_family")
    op.drop_column("material_category", "family_only")
