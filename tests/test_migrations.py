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
