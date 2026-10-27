"""Initial BranchDesk schema baseline.

Revision ID: 20261027_0001
Revises:
Create Date: 2026-10-27
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "20261027_0001"
down_revision: Union[str, Sequence[str], None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Create initial schema, or adopt tables created by the pre-Alembic app."""
    inspector = sa.inspect(op.get_bind())

    if not inspector.has_table("charging_stations"):
        op.create_table(
            "charging_stations",
            sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
            sa.Column("station_code", sa.String(length=255), nullable=False),
            sa.Column("connector_type", sa.String(length=255), nullable=False),
            sa.Column("status", sa.String(length=50), nullable=False),
            sa.Column("max_power_kw", sa.Integer(), nullable=False),
            sa.PrimaryKeyConstraint("id"),
            sa.UniqueConstraint("station_code"),
        )

    if not inspector.has_table("sync_outbox"):
        op.create_table(
            "sync_outbox",
            sa.Column("operation_id", sa.String(length=36), nullable=False),
            sa.Column("origin_node", sa.String(length=50), nullable=False),
            sa.Column("target_node", sa.String(length=50), nullable=False),
            sa.Column("entity_type", sa.String(length=50), nullable=False),
            sa.Column("entity_code", sa.String(length=255), nullable=False),
            sa.Column("operation_type", sa.String(length=20), nullable=False),
            sa.Column("payload", sa.Text(), nullable=False),
            sa.Column("status", sa.String(length=20), nullable=False),
            sa.Column("created_at", sa.String(length=64), nullable=False),
            sa.Column("attempt_count", sa.Integer(), nullable=False),
            sa.Column("last_error", sa.Text(), nullable=True),
            sa.PrimaryKeyConstraint("operation_id"),
        )

    if not inspector.has_table("applied_operations"):
        op.create_table(
            "applied_operations",
            sa.Column("operation_id", sa.String(length=36), nullable=False),
            sa.Column("origin_node", sa.String(length=50), nullable=False),
            sa.Column("operation_type", sa.String(length=20), nullable=False),
            sa.Column("applied_at", sa.String(length=64), nullable=False),
            sa.PrimaryKeyConstraint("operation_id"),
        )


def downgrade() -> None:
    inspector = sa.inspect(op.get_bind())

    if inspector.has_table("applied_operations"):
        op.drop_table("applied_operations")
    if inspector.has_table("sync_outbox"):
        op.drop_table("sync_outbox")
    if inspector.has_table("charging_stations"):
        op.drop_table("charging_stations")
