import os
from pathlib import Path
import sqlite3

PROJECT_ROOT = Path(__file__).resolve().parent.parent


def get_db_path() -> Path:
    """Return configured database path from environment or default to stations.db."""
    return Path(os.getenv("SQLITE_DB_PATH", PROJECT_ROOT / "stations.db"))


def get_db_connection() -> sqlite3.Connection:
    """Return a new SQLite database connection configured with sqlite3.Row."""
    conn = sqlite3.connect(get_db_path())
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    """Initialize SQLite tables for charging stations, outbox, and applied operations."""
    with get_db_connection() as conn:
        cursor = conn.cursor()

        # 1. Charging stations table
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS charging_stations (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                station_code TEXT UNIQUE NOT NULL,
                connector_type TEXT NOT NULL,
                status TEXT NOT NULL,
                max_power_kw INTEGER NOT NULL
            )
            """
        )

        # 2. Outbox table for durable sync operations
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS sync_outbox (
                operation_id TEXT PRIMARY KEY,
                origin_node TEXT NOT NULL,
                target_node TEXT NOT NULL,
                entity_type TEXT NOT NULL,
                entity_code TEXT NOT NULL,
                operation_type TEXT NOT NULL,
                payload TEXT NOT NULL,
                status TEXT NOT NULL,
                created_at TEXT NOT NULL,
                attempt_count INTEGER DEFAULT 0,
                last_error TEXT
            )
            """
        )

        # 3. Idempotency table tracking applied operations
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS applied_operations (
                operation_id TEXT PRIMARY KEY,
                origin_node TEXT NOT NULL,
                operation_type TEXT NOT NULL,
                applied_at TEXT NOT NULL
            )
            """
        )

        # Seed initial stations if charging_stations is empty
        cursor.execute("SELECT COUNT(*) FROM charging_stations")
        count = cursor.fetchone()[0]
        if count == 0:
            cursor.executemany(
                """
                INSERT INTO charging_stations (station_code, connector_type, status, max_power_kw)
                VALUES (?, ?, ?, ?)
                """,
                [
                    ("OC Central Ultra", "CCS / Ultra-Fast", "free", 150),
                    ("Landererova Normal", "Type 2 / AC", "charging", 22),
                ],
            )
        conn.commit()
