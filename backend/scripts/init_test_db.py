"""Create and migrate the isolated PostgreSQL test database without resetting data."""

import os
import subprocess
import sys
from pathlib import Path

from sqlalchemy import create_engine, text

from app.core.config import settings


def main() -> None:
    test_url = settings.test_database_url
    if not test_url or not test_url.endswith("/saidtwice_test"):
        raise SystemExit("TEST_DATABASE_URL must target the isolated saidtwice_test database")
    admin = create_engine(settings.database_url, isolation_level="AUTOCOMMIT")
    with admin.connect() as connection:
        if not connection.execute(text("SELECT 1 FROM pg_database WHERE datname = 'saidtwice_test'")).first():
            connection.execute(text("CREATE DATABASE saidtwice_test"))
    admin.dispose()
    env = os.environ.copy()
    env["DATABASE_URL"] = test_url
    subprocess.run(
        [sys.executable, "-m", "alembic", "upgrade", "head"],
        cwd=Path(__file__).resolve().parents[1],
        env=env,
        check=True,
    )
    print("Isolated saidtwice_test database is ready and migrated")


if __name__ == "__main__":
    main()
