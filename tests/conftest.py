import os
from pathlib import Path
import pytest

TEST_DB_PATH = Path(__file__).resolve().parent / "test_suite.db"


@pytest.fixture(autouse=True, scope="session")
def setup_test_db():
    """Point tests to an isolated test SQLite database so dev stations.db is untouched."""
    os.environ["SQLITE_DB_PATH"] = str(TEST_DB_PATH)
    import app.db

    app.db.DB_PATH = TEST_DB_PATH
    app.db.init_db()
    yield
    if TEST_DB_PATH.exists():
        try:
            TEST_DB_PATH.unlink()
        except Exception:
            pass

