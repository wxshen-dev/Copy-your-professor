"""Course-scoped concept groups, directed relations, and reasoning routes.

Revision ID: 0008_graph_foundation
Revises: 0007_module_resource_index
"""

from alembic import op
import sqlalchemy as sa

revision = "0008_graph_foundation"
down_revision = "0007_module_resource_index"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "concept_group",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("course_id", sa.Integer(), sa.ForeignKey("course.id"), nullable=False),
        sa.Column("position", sa.Integer(), nullable=False),
        sa.Column("title", sa.String(240), nullable=False),
        sa.Column("subtitle", sa.String(240)),
        sa.UniqueConstraint("course_id", "position", name="uq_group_course_position"),
    )
    op.add_column("knowledge_point", sa.Column("group_id", sa.Integer(), sa.ForeignKey("concept_group.id")))
    op.add_column("knowledge_point", sa.Column("map_order", sa.Integer()))
    op.add_column("knowledge_point", sa.Column("reference_key", sa.String(80)))
    op.add_column("knowledge_point", sa.Column("evidence_level", sa.String(3), server_default="E0", nullable=False))
    op.add_column("knowledge_point", sa.Column("assessment_scope", sa.String(12), server_default="unknown", nullable=False))
    op.add_column("knowledge_point", sa.Column("provenance", sa.String(24), server_default="student", nullable=False))
    op.create_unique_constraint("uq_knowledge_course_reference_key", "knowledge_point", ["course_id", "reference_key"])
    op.create_check_constraint("knowledge_evidence_level_valid", "knowledge_point", "evidence_level IN ('E0','E1','E2','E3')")
    op.create_check_constraint("knowledge_scope_valid", "knowledge_point", "assessment_scope IN ('unknown','in','out')")
    op.create_check_constraint("knowledge_provenance_valid", "knowledge_point", "provenance IN ('student','reference_fixture','accepted_candidate')")
    op.create_table(
        "knowledge_relation",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("course_id", sa.Integer(), sa.ForeignKey("course.id"), nullable=False),
        sa.Column("source_id", sa.Integer(), sa.ForeignKey("knowledge_point.id"), nullable=False),
        sa.Column("target_id", sa.Integer(), sa.ForeignKey("knowledge_point.id"), nullable=False),
        sa.Column("relation_type", sa.String(32), nullable=False),
        sa.Column("label", sa.String(160), server_default="", nullable=False),
        sa.Column("provenance", sa.String(24), server_default="student", nullable=False),
        sa.UniqueConstraint("course_id", "source_id", "target_id", "relation_type", name="uq_relation_course_pair_type"),
        sa.CheckConstraint("source_id <> target_id", name="relation_distinct_nodes"),
    )
    op.create_index("ix_relation_course_source", "knowledge_relation", ["course_id", "source_id"])
    op.create_index("ix_relation_course_target", "knowledge_relation", ["course_id", "target_id"])
    op.create_table(
        "reasoning_route",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("course_id", sa.Integer(), sa.ForeignKey("course.id"), nullable=False),
        sa.Column("position", sa.Integer(), nullable=False),
        sa.Column("title", sa.String(240), nullable=False),
        sa.Column("question", sa.Text()),
        sa.Column("provenance", sa.String(24), server_default="student", nullable=False),
    )
    op.create_index("ix_route_course_position", "reasoning_route", ["course_id", "position", "id"])
    op.create_table(
        "route_step",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("route_id", sa.Integer(), sa.ForeignKey("reasoning_route.id"), nullable=False),
        sa.Column("concept_id", sa.Integer(), sa.ForeignKey("knowledge_point.id"), nullable=False),
        sa.Column("position", sa.Integer(), nullable=False),
        sa.Column("guidance", sa.Text(), server_default="", nullable=False),
        sa.UniqueConstraint("route_id", "position", name="uq_route_step_position"),
    )


def downgrade() -> None:
    op.drop_table("route_step")
    op.drop_index("ix_route_course_position", table_name="reasoning_route")
    op.drop_table("reasoning_route")
    op.drop_index("ix_relation_course_target", table_name="knowledge_relation")
    op.drop_index("ix_relation_course_source", table_name="knowledge_relation")
    op.drop_table("knowledge_relation")
    op.drop_constraint("knowledge_provenance_valid", "knowledge_point", type_="check")
    op.drop_constraint("knowledge_scope_valid", "knowledge_point", type_="check")
    op.drop_constraint("knowledge_evidence_level_valid", "knowledge_point", type_="check")
    op.drop_constraint("uq_knowledge_course_reference_key", "knowledge_point", type_="unique")
    for name in ("provenance", "assessment_scope", "evidence_level", "reference_key", "map_order", "group_id"):
        op.drop_column("knowledge_point", name)
    op.drop_table("concept_group")
