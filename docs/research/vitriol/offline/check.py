"""Run from the trusted extracted source root, passing the first install's record directory."""

import hashlib
import json
import sys
from http.client import HTTPConnection
from pathlib import Path
from threading import Thread

from experiments.vitriol.server import LabServer

base = Path(sys.argv[1])
with LabServer(0) as server:
    thread = Thread(target=server.serve_forever)
    thread.start()
    try:
        for method, path, expected in [
            ("GET", "/create", 200), ("GET", "/api/world-catalog", 200),
            ("POST", "/api/run", 200), ("POST", "/api/run", 403), ("POST", "/api/run", 415),
        ]:
            conn = HTTPConnection(*server.server_address, timeout=75)
            headers = {"X-Vitriol": "1"} if expected != 403 else {}
            if expected != 415:
                headers["Content-Type"] = "application/json"
            body = (base / "input.json").read_bytes() if method == "POST" else None
            conn.request(method, path, body, headers)
            reply = conn.getresponse()
            raw = reply.read()
            conn.close()
            print(path, reply.status, len(raw), hashlib.sha256(raw).hexdigest())
            assert reply.status == expected
            if expected == 200 and method == "POST":
                assert raw + b"\n" == (base / "exchange.json").read_bytes()
            if path == "/api/world-catalog":
                assert json.loads(raw)
    finally:
        server.shutdown()
        thread.join()
