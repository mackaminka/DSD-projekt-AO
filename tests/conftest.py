import os
from pathlib import Path

import pytest

TEST_DB_PATH = Path(__file__).resolve().parent / "test_suite.db"


@pytest.fixture(autouse=True, scope="session")
def setup_test_db():
    """Run tests against an isolated SQLite DB while production uses PostgreSQL."""
    os.environ.pop("SQLITE_DB_PATH", None)
    os.environ["DATABASE_URL"] = f"sqlite:///{TEST_DB_PATH.as_posix()}"

    import app.db

    app.db.init_db()
    yield

    app.db.get_engine().dispose()
    if TEST_DB_PATH.exists():
        try:
            TEST_DB_PATH.unlink()
        except Exception:
            pass
