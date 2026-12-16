"""Allow a syllabus as a broad manual choice or a course category's parent."""

from alembic import op

revision = "0031_syllabus_group"
down_revision = "0030_purpose_only"
branch_labels = None
depends_on = None


def _constraints(include_syllabus: bool):
    choices = "'assignments','exams','reading','class','updates','info'"
    if include_syllabus:
        choices += ",'syllabus'"
    for table, column, name in (
        ("course_category", "family", "ck_course_category_family"),
        ("classification_suggestion", "proposed_family", "ck_classification_suggestion_family"),
        ("material_category", "family_only", "ck_material_category_family_only"),
        ("classification_suggestion", "previous_family", "ck_classification_suggestion_previous_family"),
    ):
        op.drop_constraint(name, table, type_="check")
        op.create_check_constraint(name, table, f"{column} IN ({choices})")


def upgrade():
    _constraints(True)


def downgrade():
    # PostgreSQL rejects the downgrade if a syllabus choice would be lost.
    _constraints(False)
