"""Read-only Canvas identity, modules, resources, sync runs and assessments.

Revision ID: 0004_canvas_metadata
Revises: 0003_recent_task_index
"""

from alembic import op
import sqlalchemy as sa

revision = "0004_canvas_metadata"
down_revision = "0003_recent_task_index"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "canvas_link",
        sa.Column("course_id", sa.Integer(), sa.ForeignKey("course.id"), primary_key=True),
        sa.Column("external_course_id", sa.BigInteger(), unique=True, nullable=False),
        sa.Column("linked_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_table(
        "course_module",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("course_id", sa.Integer(), sa.ForeignKey("course.id"), nullable=False),
        sa.Column("external_id", sa.BigInteger(), nullable=False),
        sa.Column("title", sa.String(240), nullable=False),
        sa.Column("position", sa.Integer(), nullable=False),
        sa.UniqueConstraint("course_id", "external_id", name="uq_module_course_external"),
    )
    op.create_index("ix_module_course_position", "course_module", ["course_id", "position", "id"])
    op.create_table(
        "canvas_resource",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("course_id", sa.Integer(), sa.ForeignKey("course.id"), nullable=False),
        sa.Column("resource_type", sa.String(32), nullable=False),
        sa.Column("external_id", sa.String(240), nullable=False),
        sa.Column("title", sa.String(240), nullable=False),
        sa.Column("html_url", sa.Text()),
        sa.Column("status", sa.String(24), nullable=False),
        sa.Column("material_id", sa.Integer(), sa.ForeignKey("material.id")),
        sa.Column("content_hash", sa.String(64)),
        sa.Column("error", sa.Text()),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.UniqueConstraint("course_id", "resource_type", "external_id", name="uq_canvas_resource_identity"),
    )
    op.create_index("ix_canvas_resource_course_status", "canvas_resource", ["course_id", "status"])
    op.create_table(
        "module_item",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("module_id", sa.Integer(), sa.ForeignKey("course_module.id"), nullable=False),
        sa.Column("external_id", sa.BigInteger(), nullable=False),
        sa.Column("canvas_resource_id", sa.Integer(), sa.ForeignKey("canvas_resource.id")),
        sa.Column("position", sa.Integer(), nullable=False),
        sa.Column("title", sa.String(240), nullable=False),
        sa.Column("item_type", sa.String(32), nullable=False),
        sa.Column("html_url", sa.Text()),
        sa.Column("locked", sa.Boolean(), server_default=sa.false(), nullable=False),
        sa.UniqueConstraint("module_id", "external_id", name="uq_module_item_identity"),
    )
    op.create_index("ix_module_item_module_position", "module_item", ["module_id", "position", "id"])
    op.create_table(
        "sync_run",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("course_id", sa.Integer(), sa.ForeignKey("course.id"), nullable=False),
        sa.Column("status", sa.String(24), nullable=False),
        sa.Column("resource_count", sa.Integer(), server_default="0", nullable=False),
        sa.Column("ready_count", sa.Integer(), server_default="0", nullable=False),
        sa.Column("attention_count", sa.Integer(), server_default="0", nullable=False),
        sa.Column("error", sa.Text()),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("finished_at", sa.DateTime(timezone=True)),
    )
    op.create_index("ix_sync_run_course_created", "sync_run", ["course_id", "created_at", "id"])
    op.create_table(
        "assessment_event",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("course_id", sa.Integer(), sa.ForeignKey("course.id"), nullable=False),
        sa.Column("external_id", sa.BigInteger(), nullable=False),
        sa.Column("title", sa.String(240), nullable=False),
        sa.Column("due_at", sa.DateTime(timezone=True)),
        sa.Column("html_url", sa.Text()),
        sa.Column("points_possible", sa.Float()),
        sa.UniqueConstraint("course_id", "external_id", name="uq_assessment_course_external"),
    )
    op.create_index("ix_assessment_course_due", "assessment_event", ["course_id", "due_at", "id"])


def downgrade() -> None:
    op.drop_index("ix_assessment_course_due", table_name="assessment_event")
    op.drop_table("assessment_event")
    op.drop_index("ix_sync_run_course_created", table_name="sync_run")
    op.drop_table("sync_run")
    op.drop_index("ix_module_item_module_position", table_name="module_item")
    op.drop_table("module_item")
    op.drop_index("ix_canvas_resource_course_status", table_name="canvas_resource")
    op.drop_table("canvas_resource")
    op.drop_index("ix_module_course_position", table_name="course_module")
    op.drop_table("course_module")
    op.drop_table("canvas_link")
