"""Run the web browser regression against an isolated local PostgreSQL cluster."""
import os
import subprocess
from pathlib import Path

from verify_postgresql import DB, cluster


if __name__ == "__main__":
    with cluster() as database:
        connection = (f"Host=127.0.0.1;Port={database.port};Database={DB};Username=postgres;"
                      f"Password={database.env['PGPASSWORD']};GssEncryptionMode=Disable")
        result = subprocess.run(
            ["node", "verification/focused-web.cjs"], cwd=Path(__file__).resolve().parents[1],
            env=dict(os.environ, ILEARN_QA_POSTGRES=connection), timeout=180,
        )
        raise SystemExit(result.returncode)
