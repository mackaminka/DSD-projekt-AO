import os
from pathlib import Path

import pytest

TEST_DB_PATH = Path(__file__).resolve().parent / "test_suite.db"


@pytest.fixture(autouse=True, scope="session")
def setup_test_environment():
    """Isolate tests from the real Docker Compose cluster.

    Tests use their own SQLite database and intentionally unreachable peer URLs,
    so background sync can never send test data to NODE2/NODE3 running on the
    developer's machine.
    """
    os.environ.pop("SQLITE_DB_PATH", None)
    os.environ["DATABASE_URL"] = f"sqlite:///{TEST_DB_PATH.as_posix()}"
    os.environ["NODE_ID"] = "node1"

    # Never let tests talk to the real Compose nodes on ports 8001-8003.
    os.environ["NODE1_URL"] = "http://127.0.0.1:65531"
    os.environ["NODE2_URL"] = "http://127.0.0.1:65532"
    os.environ["NODE3_URL"] = "http://127.0.0.1:65533"

    import app.db

    app.db.init_db()
    yield

    app.db.get_engine().dispose()
    if TEST_DB_PATH.exists():
        try:
            TEST_DB_PATH.unlink()
        except Exception:
            pass
