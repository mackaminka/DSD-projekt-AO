"""Wait for local PostgreSQL before migration; do not retry failed migrations."""
import os
import time
from sqlalchemy import text
from sqlalchemy.exc import OperationalError
from app.db import get_engine


def wait_for_db(timeout=120, interval=2):
    deadline = time.monotonic() + timeout
    while True:
        try:
            with get_engine().connect() as conn:
                conn.execute(text("SELECT 1"))
            return
        except OperationalError:
            if time.monotonic() >= deadline:
                raise RuntimeError("Database not ready within startup deadline") from None
            print("Waiting for local database", flush=True)
            time.sleep(interval)


def main():
    import subprocess
    import sys
    wait_for_db()
    subprocess.run(["alembic", "upgrade", "head"], check=True)
    os.execv(sys.executable, [sys.executable, "-m", "uvicorn", "app.main:app",
                             "--host", "0.0.0.0", "--port", "8000"])


if __name__ == "__main__":
    main()
