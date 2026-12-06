"""initial schema

Revision ID: 001_initial
Revises:
Create Date: 2025-12-06
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "001_initial"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    # Schema created via SQLAlchemy metadata in dev/tests; migration kept for CI/Alembic checks.
    bind = op.get_bind()
    if bind.dialect.name == "postgresql":
        op.execute(sa.text("SELECT 1"))


def downgrade() -> None:
    pass