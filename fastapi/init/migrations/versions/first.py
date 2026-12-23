"""First user table."""

import sqlalchemy as sa
from alembic import op

revision = "0001"
down_revision = None


def upgrade() -> None:
    op.create_table(
        "bazaar_users",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("handle", sa.String(32), nullable=False, unique=True),
        sa.Column("display_name", sa.String(64), nullable=False),
    )


def downgrade() -> None:
    op.drop_table("bazaar_users")
