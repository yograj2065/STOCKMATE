"""Exercise the built application through the Vite proxy using a temporary database."""

import json
import os
from pathlib import Path
import shutil
import socket
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
import uuid

ROOT = Path(__file__).resolve().parent


def free_port():
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


def main():
    node = shutil.which("node")
    if not node:
        raise RuntimeError("Node.js is required.")
    backend_port, web_port = free_port(), free_port()
    while backend_port == web_port:
        web_port = free_port()
    base = f"http://127.0.0.1:{web_port}"
    processes = []
    flags = subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0
    with tempfile.TemporaryDirectory(prefix="stockmate-smoke-") as temp:
        env = dict(
            os.environ,
            SQLITE_PATH=str(Path(temp) / "test.sqlite3"),
            DJANGO_DEBUG="1",
            STOCKMATE_API_TARGET=f"http://127.0.0.1:{backend_port}",
        )
        env.pop("POSTGRES_DB", None)
        with open(Path(temp) / "servers.log", "w+", encoding="utf-8") as log:
            try:
                subprocess.run(
                    [sys.executable, "manage.py", "migrate", "--noinput"],
                    cwd=ROOT / "backend",
                    env=env,
                    check=True,
                    stdout=log,
                    stderr=log,
                    creationflags=flags,
                )
                processes.append(
                    subprocess.Popen(
                        [
                            sys.executable,
                            "manage.py",
                            "runserver",
                            f"127.0.0.1:{backend_port}",
                            "--noreload",
                        ],
                        cwd=ROOT / "backend",
                        env=env,
                        stdout=log,
                        stderr=log,
                        creationflags=flags,
                    )
                )
                processes.append(
                    subprocess.Popen(
                        [
                            node,
                            "node_modules/vite/bin/vite.js",
                            "--host",
                            "127.0.0.1",
                            "--port",
                            str(web_port),
                            "--strictPort",
                            "--bypass-lock",
                        ],
                        cwd=ROOT / "frontend",
                        env=env,
                        stdout=log,
                        stderr=log,
                        creationflags=flags,
                    )
                )
                for _ in range(100):
                    if any(p.poll() is not None for p in processes):
                        raise RuntimeError("A server exited during startup.")
                    try:
                        with urllib.request.urlopen(base, timeout=1) as response:
                            assert response.status == 200
                        with urllib.request.urlopen(
                            f"http://127.0.0.1:{backend_port}/api/", timeout=1
                        ) as response:
                            pass
                        break
                    except urllib.error.HTTPError as exc:
                        if exc.code == 401:
                            break
                    except OSError:
                        pass
                    time.sleep(0.2)
                else:
                    raise RuntimeError("Servers did not start.")

                token = ""

                def request(path, body=None, binary=False):
                    headers = {"Content-Type": "application/json"}
                    if token:
                        headers["Authorization"] = "Token " + token
                    req = urllib.request.Request(
                        base + "/api/" + path,
                        headers=headers,
                        data=json.dumps(body).encode() if body is not None else None,
                    )
                    with urllib.request.urlopen(req, timeout=15) as response:
                        data = response.read()
                    return data if binary else json.loads(data)

                registered = request(
                    "register/",
                    {
                        "business_name": "Smoke shop",
                        "name": "Owner",
                        "username": "smokeowner",
                        "password": "SmokeTestPassword!927",
                    },
                )
                token = registered["token"]
                product = request(
                    "products/",
                    {
                        "name": "Notebook",
                        "code": "NB01",
                        "unit": "pcs",
                        "cost": "60",
                        "price": "100",
                        "minimum_stock": "5",
                        "active": True,
                    },
                )
                supplier = request("suppliers/", {"name": "Test supplier"})
                request(
                    "purchases/",
                    {
                        "request_id": str(uuid.uuid4()),
                        "supplier_id": supplier["id"],
                        "items": [
                            {"product_id": product["id"], "quantity": "20", "unit_cost": "60"}
                        ],
                    },
                )
                sale = request(
                    "sales/",
                    {
                        "request_id": str(uuid.uuid4()),
                        "items": [{"product_id": product["id"], "quantity": "4"}],
                    },
                )
                assert float(request("products/")[0]["stock"]) == 16
                assert float(sale["total"]) == 400
                assert float(request("reports/products/")[0]["quantity"]) == 4
                assert request(f"sales/{sale['id']}/invoice-pdf/", binary=True).startswith(b"%PDF")
                print(
                    "PASS: web server, API proxy, registration, product, purchase, sale, stock, report and PDF"
                )
            except Exception:
                log.flush()
                log.seek(0)
                print(log.read()[-6000:], file=sys.stderr)
                raise
            finally:
                for process in reversed(processes):
                    if os.name == "nt" and process.poll() is None:
                        subprocess.run(
                            ["taskkill", "/PID", str(process.pid), "/T", "/F"],
                            stdout=subprocess.DEVNULL,
                            stderr=subprocess.DEVNULL,
                            creationflags=flags,
                        )
                    else:
                        process.terminate()
                    try:
                        process.wait(timeout=10)
                    except subprocess.TimeoutExpired:
                        process.kill()
                        process.wait()


if __name__ == "__main__":
    main()
