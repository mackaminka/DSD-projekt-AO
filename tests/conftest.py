import os
import pytest


@pytest.fixture(autouse=True, scope="session")
def setup_test_environment(tmp_path_factory):
    """Use a fresh SQLite DB or explicitly dedicated empty PostgreSQL test DB."""
    from sqlalchemy import inspect
    from sqlalchemy.engine import make_url
    import app.db

    with pytest.MonkeyPatch.context() as env:
        env.delenv("SQLITE_DB_PATH", raising=False)
        env.delenv("DATABASE_URL_FILE", raising=False)
        env.delenv("SYNC_TOKEN", raising=False)
        env.delenv("SYNC_TOKEN_FILE", raising=False)
        postgres = os.getenv("BRANCHDESK_TEST_POSTGRES_URL")
        if postgres:
            url = make_url(postgres)
            if url.get_backend_name() != "postgresql" or url.database != "branchdesk_test":
                pytest.fail("Only a dedicated empty PostgreSQL database branchdesk_test is permitted")
            env.setenv("DATABASE_URL", postgres)
            if inspect(app.db.get_engine()).get_table_names():
                pytest.fail("PostgreSQL test database is not empty")
        else:
            db_path = tmp_path_factory.mktemp("branchdesk") / "test_suite.db"
            env.setenv("DATABASE_URL", f"sqlite:///{db_path.as_posix()}")
        env.setenv("NODE_ID","node1")
        for i in range(1,4):
            env.setenv(f"NODE{i}_URL",f"http://127.0.0.1:{65530+i}")
        app.db.init_db()
        yield
        app.db.get_engine().dispose()
