"""baseline schema

Revision ID: 20260322_01
Revises:
Create Date: 2026-03-22

"""
from typing import Sequence, Union

from alembic import op

from app.db.base import Base
import app.models  # noqa: F401


# revision identifiers, used by Alembic.
revision: str = "20260322_01"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    bind = op.get_bind()
    for table in Base.metadata.sorted_tables:
        table.create(bind=bind, checkfirst=True)


def downgrade() -> None:
    bind = op.get_bind()
    for table in reversed(Base.metadata.sorted_tables):
        table.drop(bind=bind, checkfirst=True)
