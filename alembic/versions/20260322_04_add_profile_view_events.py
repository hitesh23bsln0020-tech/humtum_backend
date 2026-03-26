"""add profile view events

Revision ID: 20260322_04
Revises: 20260322_03
Create Date: 2026-03-22 20:10:00
"""

from collections.abc import Sequence

from alembic import op
import sqlalchemy as sa


revision: str = "20260322_04"
down_revision: str | None = "20260322_03"
branch_labels: Sequence[str] | None = None
depends_on: Sequence[str] | None = None


def _table_exists(inspector: sa.Inspector, table_name: str) -> bool:
    return table_name in inspector.get_table_names()


def _index_exists(inspector: sa.Inspector, table_name: str, index_name: str) -> bool:
    indexes = inspector.get_indexes(table_name)
    return any(index.get("name") == index_name for index in indexes)


def upgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)

    if not _table_exists(inspector, "profile_view_events"):
        op.create_table(
            "profile_view_events",
            sa.Column("id", sa.Integer(), nullable=False),
            sa.Column("viewer_profile_id", sa.Integer(), nullable=False),
            sa.Column("target_profile_id", sa.Integer(), nullable=False),
            sa.Column("view_count", sa.Integer(), nullable=False, server_default="1"),
            sa.Column("last_viewed_at", sa.DateTime(timezone=True), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False),
            sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=True),
            sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=True),
            sa.PrimaryKeyConstraint("id"),
            sa.UniqueConstraint("viewer_profile_id", "target_profile_id", name="uq_profile_view_pair"),
        )

    if not _index_exists(inspector, "profile_view_events", "ix_profile_view_events_id"):
        op.create_index("ix_profile_view_events_id", "profile_view_events", ["id"], unique=False)
    if not _index_exists(inspector, "profile_view_events", "ix_profile_view_events_viewer_profile_id"):
        op.create_index("ix_profile_view_events_viewer_profile_id", "profile_view_events", ["viewer_profile_id"], unique=False)
    if not _index_exists(inspector, "profile_view_events", "ix_profile_view_events_target_profile_id"):
        op.create_index("ix_profile_view_events_target_profile_id", "profile_view_events", ["target_profile_id"], unique=False)


def downgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    if _table_exists(inspector, "profile_view_events"):
        op.drop_table("profile_view_events")