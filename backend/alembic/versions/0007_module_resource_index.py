"""Index resource-to-module lookup for the bounded Canvas inventory.

Revision ID: 0007_module_resource_index
Revises: 0006_material_versions
"""

from alembic import op

revision = "0007_module_resource_index"
down_revision = "0006_material_versions"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_index("ix_module_item_canvas_resource", "module_item", ["canvas_resource_id"])


def downgrade() -> None:
    op.drop_index("ix_module_item_canvas_resource", table_name="module_item")
