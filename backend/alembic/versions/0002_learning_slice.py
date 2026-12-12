"""Local materials, source anchors, user concepts, recall and tasks.

Revision ID: 0002_learning_slice
Revises: 0001_initial
"""

from alembic import op
import sqlalchemy as sa


revision = "0002_learning_slice"
down_revision = "0001_initial"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "material",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("course_id", sa.Integer(), sa.ForeignKey("course.id"), nullable=False),
        sa.Column("title", sa.String(240), nullable=False),
        sa.Column("original_name", sa.String(255)),
        sa.Column("source_kind", sa.String(32), nullable=False),
        sa.Column("status", sa.String(24), nullable=False),
        sa.Column("storage_path", sa.String(400), nullable=False),
        sa.Column("content_sha256", sa.String(64), nullable=False),
        sa.Column("byte_size", sa.Integer(), nullable=False),
        sa.Column("processing_error", sa.Text()),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.CheckConstraint("status IN ('ready', 'needs_ocr', 'failed')", name="material_status_valid"),
        sa.CheckConstraint("source_kind IN ('manual_text', 'uploaded_text', 'pdf')", name="material_source_kind_valid"),
    )
    op.create_index("ix_material_course_created", "material", ["course_id", "created_at", "id"])
    op.create_index("ix_material_course_status", "material", ["course_id", "status"])

    op.create_table(
        "processing_run",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("material_id", sa.Integer(), sa.ForeignKey("material.id"), nullable=False),
        sa.Column("status", sa.String(24), nullable=False),
        sa.Column("error", sa.Text()),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("finished_at", sa.DateTime(timezone=True)),
    )
    op.create_index("ix_processing_material_created", "processing_run", ["material_id", "created_at"])

    op.create_table(
        "source_passage",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("material_id", sa.Integer(), sa.ForeignKey("material.id"), nullable=False),
        sa.Column("locator_kind", sa.String(24), nullable=False),
        sa.Column("locator_index", sa.Integer(), nullable=False),
        sa.Column("text", sa.Text(), nullable=False),
        sa.UniqueConstraint("material_id", "locator_kind", "locator_index", name="uq_passage_material_locator"),
        sa.CheckConstraint("locator_index > 0", name="passage_locator_positive"),
    )
    op.create_index("ix_passage_material_id", "source_passage", ["material_id", "id"])

    op.create_table(
        "knowledge_point",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("course_id", sa.Integer(), sa.ForeignKey("course.id"), nullable=False),
        sa.Column("source_passage_id", sa.Integer(), sa.ForeignKey("source_passage.id"), nullable=False),
        sa.Column("title", sa.String(240), nullable=False),
        sa.Column("summary", sa.Text(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.CheckConstraint("char_length(trim(title)) > 0", name="knowledge_title_nonempty"),
    )
    op.create_index("ix_knowledge_course_created", "knowledge_point", ["course_id", "created_at", "id"])
    op.create_index("ix_knowledge_source_passage", "knowledge_point", ["source_passage_id"])

    op.create_table(
        "practice_attempt",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("course_id", sa.Integer(), sa.ForeignKey("course.id"), nullable=False),
        sa.Column("concept_id", sa.Integer(), sa.ForeignKey("knowledge_point.id"), nullable=False),
        sa.Column("answer_text", sa.Text(), nullable=False),
        sa.Column("self_rating", sa.String(16), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.CheckConstraint("self_rating IN ('unsure', 'partial', 'confident')", name="attempt_self_rating_valid"),
        sa.CheckConstraint("char_length(trim(answer_text)) > 0", name="attempt_answer_nonempty"),
    )
    op.create_index("ix_attempt_course_concept_created", "practice_attempt", ["course_id", "concept_id", "created_at", "id"])

    op.create_table(
        "study_task",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("course_id", sa.Integer(), sa.ForeignKey("course.id"), nullable=False),
        sa.Column("concept_id", sa.Integer(), sa.ForeignKey("knowledge_point.id"), nullable=False),
        sa.Column("status", sa.String(16), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("completed_at", sa.DateTime(timezone=True)),
        sa.UniqueConstraint("concept_id", name="uq_task_concept"),
        sa.CheckConstraint("status IN ('pending', 'completed')", name="task_status_valid"),
    )
    op.create_index("ix_task_course_status_created", "study_task", ["course_id", "status", "created_at", "id"])


def downgrade() -> None:
    op.drop_index("ix_task_course_status_created", table_name="study_task")
    op.drop_table("study_task")
    op.drop_index("ix_attempt_course_concept_created", table_name="practice_attempt")
    op.drop_table("practice_attempt")
    op.drop_index("ix_knowledge_source_passage", table_name="knowledge_point")
    op.drop_index("ix_knowledge_course_created", table_name="knowledge_point")
    op.drop_table("knowledge_point")
    op.drop_index("ix_passage_material_id", table_name="source_passage")
    op.drop_table("source_passage")
    op.drop_index("ix_processing_material_created", table_name="processing_run")
    op.drop_table("processing_run")
    op.drop_index("ix_material_course_status", table_name="material")
    op.drop_index("ix_material_course_created", table_name="material")
    op.drop_table("material")
