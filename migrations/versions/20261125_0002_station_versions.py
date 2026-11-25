"""Distributed station identity and conflict metadata, retaining existing data."""
from alembic import op
import sqlalchemy as sa
import uuid

revision = "20261125_0002"
down_revision = "20261027_0001"
branch_labels = None
depends_on = None


def upgrade():
    conn = op.get_bind()
    pending = conn.execute(sa.text("SELECT COUNT(*) FROM sync_outbox WHERE status = 'pending'")).scalar_one()
    if pending:
        raise RuntimeError("Drain legacy pending operations on all three nodes before upgrading; do not delete the outbox.")
    if not sa.inspect(conn).has_table("station_versions"):
        op.create_table(
            "station_versions",
            sa.Column("station_code", sa.String(255), primary_key=True),
            sa.Column("global_id", sa.String(36), nullable=False, unique=True),
            sa.Column("origin_node", sa.String(50), nullable=False),
            sa.Column("version", sa.BigInteger(), nullable=False),
            sa.Column("writer", sa.String(50), nullable=False),
            sa.Column("event_id", sa.String(36), nullable=False),
            sa.Column("deleted", sa.Boolean(), nullable=False),
        )
    for code in conn.execute(sa.text("""
        SELECT s.station_code FROM charging_stations s
        LEFT JOIN station_versions v ON s.station_code=v.station_code
        WHERE v.station_code IS NULL
    """)).scalars().all():
        conn.execute(sa.text("""
            INSERT INTO station_versions
              (station_code,global_id,origin_node,version,writer,event_id,deleted)
            VALUES (:code,:gid,'legacy',0,'','',false)
        """), {"code":code, "gid":str(uuid.uuid5(uuid.NAMESPACE_URL,"branchdesk:station:"+code))})


def downgrade():
    raise RuntimeError("Destructive downgrade would discard tombstones and versions. Restore a coordinated pre-upgrade backup instead.")
