"""Saved originals, file references and current student submission metadata."""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import ARRAY

revision = "0026_canvas_monitor"
down_revision = "0025_assignment_rubric"
branch_labels = None
depends_on = None

fields = {
    "submission_types": ARRAY(sa.Text()),
    "submission_state": sa.String(24),
    "submitted_at": sa.DateTime(timezone=True),
    "checked_at": sa.DateTime(timezone=True),
    "submission_late": sa.Boolean(),
    "submission_locked": sa.Boolean(),
}


def constraints(extended):
    for name, options, extra in (
        ("source_kind", ("manual_text", "uploaded_text", "pdf", "canvas_html", "lecture_transcript"), "attachment"),
        ("status", ("ready", "needs_ocr", "failed"), "saved"),
    ):
        key = f"material_{name}_valid"
        op.drop_constraint(key, "material", type_="check")
        values = options + (extra,) if extended else options
        op.create_check_constraint(key, "material", f"{name} IN {values}")


def upgrade():
    constraints(True)
    op.add_column("canvas_resource", sa.Column("file_version", sa.Text()))
    op.add_column("canvas_resource", sa.Column("file_ids", ARRAY(sa.BigInteger())))
    for name, kind in fields.items():
        op.add_column("assessment_event", sa.Column(name, kind))


def downgrade():
    # A downgrade with saved attachments must fail rather than erase originals.
    constraints(False)
    for name in fields:
        op.drop_column("assessment_event", name)
    op.drop_column("canvas_resource", "file_ids")
    op.drop_column("canvas_resource", "file_version")
