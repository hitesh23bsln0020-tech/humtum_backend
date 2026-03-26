"""add match requests

Revision ID: 20260322_03
Revises: 20260322_02
Create Date: 2026-03-22

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = "20260322_03"
down_revision: Union[str, None] = "20260322_02"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    table_name = "profile_match_requests"

    if not inspector.has_table(table_name):
        op.create_table(
            table_name,
            sa.Column("id", sa.Integer(), nullable=False),
            sa.Column("sender_profile_id", sa.Integer(), nullable=False),
            sa.Column("receiver_profile_id", sa.Integer(), nullable=False),
            sa.Column("status", sa.String(length=20), nullable=False),
            sa.Column("message", sa.Text(), nullable=True),
            sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
            sa.Column("responded_at", sa.DateTime(timezone=True), nullable=True),
            sa.PrimaryKeyConstraint("id"),
            sa.UniqueConstraint("sender_profile_id", "receiver_profile_id", name="uq_match_request_pair"),
        )

    existing_indexes = {idx.get("name") for idx in inspector.get_indexes(table_name)}
    id_idx = op.f("ix_profile_match_requests_id")
    sender_idx = op.f("ix_profile_match_requests_sender_profile_id")
    receiver_idx = op.f("ix_profile_match_requests_receiver_profile_id")

    if id_idx not in existing_indexes:
        op.create_index(id_idx, table_name, ["id"], unique=False)

    if sender_idx not in existing_indexes:
        op.create_index(sender_idx, table_name, ["sender_profile_id"], unique=False)

    if receiver_idx not in existing_indexes:
        op.create_index(receiver_idx, table_name, ["receiver_profile_id"], unique=False)


def downgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    table_name = "profile_match_requests"

    if not inspector.has_table(table_name):
        return

    existing_indexes = {idx.get("name") for idx in inspector.get_indexes(table_name)}
    receiver_idx = op.f("ix_profile_match_requests_receiver_profile_id")
    sender_idx = op.f("ix_profile_match_requests_sender_profile_id")
    id_idx = op.f("ix_profile_match_requests_id")

    if receiver_idx in existing_indexes:
        op.drop_index(receiver_idx, table_name=table_name)
    if sender_idx in existing_indexes:
        op.drop_index(sender_idx, table_name=table_name)
    if id_idx in existing_indexes:
        op.drop_index(id_idx, table_name=table_name)

    op.drop_table(table_name)
