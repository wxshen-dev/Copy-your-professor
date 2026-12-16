"""Optional broad groups for course categories and unaccepted drafts."""

import sqlalchemy as sa
from alembic import op

revision = "0029_purpose_families"
down_revision = "0028_material_categories"
branch_labels = None
depends_on = None


def upgrade():
    for table, column in (
        ("course_category", "family"),
        ("classification_suggestion", "proposed_family"),
    ):
        op.add_column(table, sa.Column(column, sa.String(16)))
        op.create_check_constraint(
            f"ck_{table}_family",
            table,
            f"{column} IN ('assignments','exams','reading','class','updates','info')",
        )
    # Only the three built-in snapshots created by 0028, never user or model labels.
    op.execute("""
        UPDATE course_category SET family=CASE name
            WHEN 'Readings' THEN 'reading'
            WHEN 'Preparation' THEN 'class'
            WHEN 'Class activities' THEN 'class' END
        WHERE origin='imported'
    """)


def downgrade():
    op.drop_column("classification_suggestion", "proposed_family")
    op.drop_column("course_category", "family")
