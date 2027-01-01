"""Index owner-scoped completion filters without changing the item contract."""

from alembic import op

revision = "0002"
down_revision = "0001"


def upgrade():
    op.create_index("ix_items_owner_completed", "items", ["owner_id", "completed"])


def downgrade():
    op.drop_index("ix_items_owner_completed", table_name="items")
