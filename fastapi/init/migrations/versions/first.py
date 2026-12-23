"""First user table."""

import sqlalchemy as sa  # noqa: F401
from alembic import op  # noqa: F401

revision = "0001"
down_revision = None


def upgrade() -> None:
    raise NotImplementedError("TODO 2: create bazaar_users")


def downgrade() -> None:
    raise NotImplementedError("TODO 2: remove bazaar_users")
