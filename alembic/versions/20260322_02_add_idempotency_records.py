"""add idempotency records

Revision ID: 20260322_02
Revises: 20260322_01
Create Date: 2026-03-22

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = "20260322_02"
down_revision: Union[str, None] = "20260322_01"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    table_name = "idempotency_records"

    if not inspector.has_table(table_name):
        op.create_table(
            table_name,
            sa.Column("id", sa.Integer(), nullable=False),
            sa.Column("requester_profile_id", sa.Integer(), nullable=False),
            sa.Column("idem_key", sa.String(length=128), nullable=False),
            sa.Column("endpoint", sa.String(length=120), nullable=False),
            sa.Column("response_json", sa.Text(), nullable=False),
            sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
            sa.PrimaryKeyConstraint("id"),
            sa.UniqueConstraint(
                "requester_profile_id",
                "idem_key",
                "endpoint",
                name="uq_idem_requester_key_endpoint",
            ),
        )

    existing_indexes = {idx.get("name") for idx in inspector.get_indexes(table_name)}
    id_index_name = op.f("ix_idempotency_records_id")
    requester_index_name = op.f("ix_idempotency_records_requester_profile_id")

    if id_index_name not in existing_indexes:
        op.create_index(id_index_name, table_name, ["id"], unique=False)

    if requester_index_name not in existing_indexes:
        op.create_index(requester_index_name, table_name, ["requester_profile_id"], unique=False)


def downgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    table_name = "idempotency_records"

    if not inspector.has_table(table_name):
        return

    existing_indexes = {idx.get("name") for idx in inspector.get_indexes(table_name)}
    requester_index_name = op.f("ix_idempotency_records_requester_profile_id")
    id_index_name = op.f("ix_idempotency_records_id")

    if requester_index_name in existing_indexes:
        op.drop_index(requester_index_name, table_name=table_name)

    if id_index_name in existing_indexes:
        op.drop_index(id_index_name, table_name=table_name)

    op.drop_table(table_name)
