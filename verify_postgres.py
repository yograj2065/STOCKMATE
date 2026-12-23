"""Run tests against a temporary, loopback-only PostgreSQL cluster."""

import os
from pathlib import Path
import shutil
import socket
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parent


def postgres_bin():
    if os.environ.get("PG_BIN"):
        return Path(os.environ["PG_BIN"])
    executable = shutil.which("initdb")
    if executable:
        return Path(executable).parent
    installed = sorted(Path("C:/Program Files/PostgreSQL").glob("*/bin"), reverse=True)
    if installed:
        return installed[0]
    raise RuntimeError("Install PostgreSQL or set PG_BIN to its bin directory.")


def main():
    binaries = postgres_bin()
    suffix = ".exe" if os.name == "nt" else ""
    initdb, pg_ctl = str(binaries / ("initdb" + suffix)), str(binaries / ("pg_ctl" + suffix))
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
    flags = subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0
    with tempfile.TemporaryDirectory(prefix="stockmate-postgres-") as temp:
        data = str(Path(temp) / "data")
        subprocess.run(
            [initdb, "-D", data, "-A", "trust", "-U", "stockmate", "-E", "UTF8"],
            check=True,
            creationflags=flags,
        )
        started = False
        try:
            subprocess.run(
                [
                    pg_ctl,
                    "-D",
                    data,
                    "-l",
                    str(Path(temp) / "postgres.log"),
                    "-o",
                    f"-h 127.0.0.1 -p {port}",
                    "-w",
                    "-t",
                    "30",
                    "start",
                ],
                check=True,
                creationflags=flags,
            )
            started = True
            env = dict(
                os.environ,
                POSTGRES_DB="postgres",
                POSTGRES_USER="stockmate",
                POSTGRES_PASSWORD="",
                POSTGRES_HOST="127.0.0.1",
                POSTGRES_PORT=str(port),
                DJANGO_DEBUG="1",
            )
            result = subprocess.run(
                [sys.executable, "manage.py", "test", "inventory", "--noinput"],
                cwd=ROOT / "backend",
                env=env,
                creationflags=flags,
            )
            return result.returncode
        finally:
            if started:
                subprocess.run(
                    [pg_ctl, "-D", data, "-m", "fast", "-w", "stop"],
                    check=True,
                    creationflags=flags,
                )


if __name__ == "__main__":
    sys.exit(main())
