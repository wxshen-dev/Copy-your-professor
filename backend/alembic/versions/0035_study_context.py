"""Course map review, selected references and session-scoped study context."""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import JSONB

revision = "0035_study_context"
down_revision = "0034_classroom_language"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column("course", sa.Column("map_review", JSONB))
    op.add_column("lecture_session", sa.Column("brief", JSONB))
    op.add_column("lecture_session", sa.Column("recap", JSONB))
    op.alter_column("discussion_question", "segment_id", nullable=True)
    op.create_table("concept_reference",
        sa.Column("concept_id", sa.Integer(), sa.ForeignKey("knowledge_point.id", ondelete="CASCADE"), primary_key=True),
        sa.Column("passage_id", sa.Integer(), sa.ForeignKey("source_passage.id"), primary_key=True))


def downgrade():
    if op.get_bind().scalar(sa.text("SELECT EXISTS (SELECT 1 FROM discussion_question WHERE segment_id IS NULL)")):
        raise RuntimeError("Pasted questions cannot be downgraded to transcript turns.")
    op.alter_column("discussion_question", "segment_id", nullable=False)
    op.drop_table("concept_reference")
    op.drop_column("lecture_session", "recap")
    op.drop_column("lecture_session", "brief")
    op.drop_column("course", "map_review")
