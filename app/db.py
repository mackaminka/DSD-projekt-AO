import os
import uuid
from pathlib import Path
import time

from sqlalchemy import (
    BigInteger,
    Boolean,
    Column,
    Integer,
    MetaData,
    String,
    Table,
    Text,
    create_engine,
    func,
    select,
    text,
)
from sqlalchemy.engine import Connection, Engine, make_url
from sqlalchemy.exc import OperationalError

PROJECT_ROOT = Path(__file__).resolve().parent.parent

metadata = MetaData()

charging_stations = Table(
    "charging_stations",
    metadata,
    Column("id", Integer, primary_key=True, autoincrement=True),
    Column("station_code", String(255), unique=True, nullable=False),
    Column("connector_type", String(255), nullable=False),
    Column("status", String(50), nullable=False),
    Column("max_power_kw", Integer, nullable=False),
)

station_versions = Table(
    "station_versions",
    metadata,
    Column("station_code", String(255), primary_key=True),
    Column("global_id", String(36), unique=True, nullable=False),
    Column("origin_node", String(50), nullable=False),
    Column("version", BigInteger, nullable=False),
    Column("writer", String(50), nullable=False),
    Column("event_id", String(36), nullable=False),
    Column("deleted", Boolean, nullable=False),
)

sync_outbox = Table(
    "sync_outbox",
    metadata,
    Column("operation_id", String(36), primary_key=True),
    Column("origin_node", String(50), nullable=False),
    Column("target_node", String(50), nullable=False),
    Column("entity_type", String(50), nullable=False),
    Column("entity_code", String(255), nullable=False),
    Column("operation_type", String(20), nullable=False),
    Column("payload", Text, nullable=False),
    Column("status", String(20), nullable=False),
    Column("created_at", String(64), nullable=False),
    Column("attempt_count", Integer, nullable=False, default=0),
    Column("last_error", Text),
)

applied_operations = Table(
    "applied_operations",
    metadata,
    Column("operation_id", String(36), primary_key=True),
    Column("origin_node", String(50), nullable=False),
    Column("operation_type", String(20), nullable=False),
    Column("applied_at", String(64), nullable=False),
)

_engine: Engine | None = None
_engine_url: str | None = None


def get_database_url() -> str:
    """Return DATABASE_URL or fall back to a local SQLite database for direct dev/tests."""
    secret_path = os.getenv("DATABASE_URL_FILE")
    if secret_path:
        return Path(secret_path).read_text(encoding="utf-8").strip()
    explicit_url = os.getenv("DATABASE_URL")
    if explicit_url:
        return explicit_url

    sqlite_path = Path(
        os.getenv("SQLITE_DB_PATH", PROJECT_ROOT / "stations.db")
    ).resolve()
    sqlite_path.parent.mkdir(parents=True, exist_ok=True)
    return f"sqlite:///{sqlite_path.as_posix()}"


def get_database_backend() -> str:
    """Return active SQLAlchemy backend name, e.g. sqlite or postgresql."""
    return make_url(get_database_url()).get_backend_name()


def get_engine() -> Engine:
    """Return cached SQLAlchemy engine for the current DATABASE_URL."""
    global _engine, _engine_url

    url = get_database_url()
    if _engine is None or _engine_url != url:
        if _engine is not None:
            _engine.dispose()

        kwargs = {"pool_pre_ping": True, "pool_timeout": 5}
        if url.startswith("postgresql"):
            kwargs["connect_args"] = {"connect_timeout": 4}
        if url.startswith("sqlite:"):
            kwargs["connect_args"] = {"check_same_thread": False}

        _engine = create_engine(url, **kwargs)
        _engine_url = url

    return _engine


def get_db_connection() -> Connection:
    """Open a SQLAlchemy connection to the active node database."""
    return get_engine().connect()


def station_global_id(code: str) -> str:
    """Stable UUID for the globally unique natural station code."""
    return str(uuid.uuid5(uuid.NAMESPACE_URL, "branchdesk:station:" + code))


def lock_station_writes(conn: Connection) -> None:
    """Serialize station mutations, inbox deduplication and version allocation."""
    if conn.dialect.name == "postgresql":
        conn.execute(text("SELECT pg_advisory_xact_lock(724031)"))
    elif conn.dialect.name == "sqlite":
        conn.exec_driver_sql("BEGIN IMMEDIATE")
    else:
        raise RuntimeError("Unsupported database for station transaction")


def backfill_station_versions(conn: Connection) -> None:
    rows = conn.execute(text("""
        SELECT s.station_code FROM charging_stations s
        LEFT JOIN station_versions v ON v.station_code = s.station_code
        WHERE v.station_code IS NULL
    """)).scalars().all()
    for code in rows:
        conn.execute(station_versions.insert().values(
            station_code=code, global_id=station_global_id(code),
            origin_node="legacy", version=0, writer="", event_id="",
            deleted=False,
        ))


def check_database() -> bool:
    """Return True when the configured database accepts a simple query."""
    try:
        with get_db_connection() as conn:
            conn.execute(text("SELECT 1"))
        return True
    except Exception:
        return False


def init_db(max_attempts: int = 1, retry_delay_seconds: float = 1.0) -> None:
    """Create tables and seed initial data.

    Startup may retry because Swarm does not guarantee database startup ordering.
    """
    last_error: Exception | None = None

    for attempt in range(max_attempts):
        try:
            engine = get_engine()
            metadata.create_all(engine)

            with engine.begin() as conn:
                lock_station_writes(conn)
                count = conn.execute(
                    select(func.count()).select_from(charging_stations)
                ).scalar_one()

                history = sum(conn.execute(select(func.count()).select_from(table)).scalar_one()
                              for table in (station_versions, sync_outbox, applied_operations))
                # Never re-seed after all stations have been deleted.
                if count == 0 and history == 0:
                    conn.execute(
                        charging_stations.insert(),
                        [
                            {
                                "station_code": "OC Central Ultra",
                                "connector_type": "CCS / Ultra-Fast",
                                "status": "free",
                                "max_power_kw": 150,
                            },
                            {
                                "station_code": "Landererova Normal",
                                "connector_type": "Type 2 / AC",
                                "status": "charging",
                                "max_power_kw": 22,
                            },
                        ],
                    )
                backfill_station_versions(conn)
            return
        except OperationalError as exc:
            last_error = exc
            if attempt + 1 < max_attempts:
                time.sleep(retry_delay_seconds)

    if last_error is not None:
        raise last_error
