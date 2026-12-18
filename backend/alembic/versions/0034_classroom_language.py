"""Keep existing answers intact. Translations only exist for new suggestions."""
import sqlalchemy as sa
from alembic import op

revision = "0034_classroom_language"
down_revision = "0033_reference_pack"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column("local_setting", sa.Column("display_language", sa.String(12), nullable=False, server_default="en"))
    op.create_check_constraint("display_language_valid", "local_setting", "display_language IN ('en','bilingual','zh')")
    op.add_column("discussion_question", sa.Column("answer_zh", sa.Text()))
    op.add_column("discussion_question", sa.Column("explanation_en", sa.Text()))


def downgrade():
    op.drop_column("discussion_question", "explanation_en")
    op.drop_column("discussion_question", "answer_zh")
    op.drop_constraint("display_language_valid", "local_setting")
    op.drop_column("local_setting", "display_language")
