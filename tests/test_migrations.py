from pathlib import Path

from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, inspect


def test_alembic_upgrade_creates_schema(tmp_path: Path, monkeypatch) -> None:
    db_path = tmp_path / "alembic_test.db"
    database_url = f"sqlite:///{db_path.as_posix()}"
    monkeypatch.setenv("DATABASE_URL", database_url)

    config = Config("alembic.ini")
    command.upgrade(config, "head")

    engine = create_engine(database_url)
    tables = set(inspect(engine).get_table_names())
    engine.dispose()

    assert "alembic_version" in tables
    assert "charging_stations" in tables
    assert "sync_outbox" in tables
    assert "applied_operations" in tables
    assert "station_versions" in tables


def test_existing_data_is_backfilled_and_pending_blocks_upgrade(tmp_path, monkeypatch):
    from sqlalchemy import text
    import pytest
    from app.db import station_global_id
    url = f"sqlite:///{(tmp_path / 'old.db').as_posix()}"
    monkeypatch.setenv("DATABASE_URL",url)
    cfg = Config("alembic.ini")
    command.upgrade(cfg,"20261027_0001")
    engine = create_engine(url)
    with engine.begin() as conn:
        conn.execute(text("INSERT INTO charging_stations (station_code,connector_type,status,max_power_kw) VALUES ('old','CCS','free',50)"))
        conn.execute(text("""INSERT INTO sync_outbox
            (operation_id,origin_node,target_node,entity_type,entity_code,operation_type,payload,status,created_at,attempt_count)
            VALUES ('old-op','node1','node2','station','old','UPSERT','{}','pending','old',0)"""))
    with pytest.raises(RuntimeError,match="Drain legacy pending"):
        command.upgrade(cfg,"head")
    with engine.begin() as conn:
        assert conn.execute(text("SELECT COUNT(*) FROM charging_stations")).scalar_one() == 1
        conn.execute(text("UPDATE sync_outbox SET status='delivered'"))
    command.upgrade(cfg,"head")
    with engine.connect() as conn:
        row = conn.execute(text("SELECT * FROM station_versions WHERE station_code='old'")).mappings().one()
        assert row["global_id"] == station_global_id("old")
        assert row["origin_node"] == "legacy" and row["version"] == 0
        assert conn.execute(text("SELECT COUNT(*) FROM charging_stations")).scalar_one() == 1
        assert conn.execute(text("SELECT COUNT(*) FROM sync_outbox")).scalar_one() == 1
    engine.dispose()
