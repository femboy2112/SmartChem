"""Loopback-only workbench, with bounded static routes and supervised local jobs."""

from __future__ import annotations

import json
import os
import select
import socket
import subprocess
import sys
import tempfile
import threading
import time
from collections import deque
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from . import worker
from .core import LIMIT, decode
from .warm_play import ACTIONS, WarmPlay

WEB = Path(__file__).parent / "web"
ASSETS = {
    "/play": ("play.html", "text/html"),
    "/play.css": ("play.css", "text/css"),
    "/play.js": ("play.js", "text/javascript"),
    "/restart.js": ("restart.js", "text/javascript"),
    "/heat": ("heat.html", "text/html"),
    "/heat.js": ("heat.js", "text/javascript"),
    "/heat.css": ("heat.css", "text/css"),
    "/create": ("create.html", "text/html"),
    "/create.js": ("create.js", "text/javascript"),
    "/create.css": ("create.css", "text/css"),
    "/field": ("field.html", "text/html"),
    "/field.js": ("field.js", "text/javascript"),
    "/field.css": ("field.css", "text/css"),
    "/": ("index.html", "text/html"),
    "/favicon.ico": ("favicon.svg", "image/svg+xml"),
    "/app.js": ("app.js", "text/javascript"),
    "/style.css": ("style.css", "text/css"),
}
TIMEOUT = 60


def execute(operation, raw=b"", *, pin=None, cancelled=lambda: False):
    cmd = [sys.executable, "-m", "experiments.vitriol.worker", operation]
    if pin is not None:
        cmd.append(pin)
    env = dict(
        os.environ, OPENBLAS_NUM_THREADS="1", MKL_NUM_THREADS="1", OMP_NUM_THREADS="1"
    )
    deadline = time.monotonic() + TIMEOUT
    # With a pipe, a timeout can leave a partial stdin write. A bounded,
    # anonymous file makes the complete request available before process start.
    with tempfile.TemporaryFile() as stream:
        stream.write(raw)
        stream.seek(0)
        return _supervise(cmd, stream, env, deadline, cancelled)


def _supervise(cmd, stream, env, deadline, cancelled):
    with subprocess.Popen(cmd, stdin=stream, stdout=subprocess.PIPE, env=env) as job:
        try:
            while True:
                if cancelled():
                    raise InterruptedError("computation cancelled")
                if time.monotonic() >= deadline:
                    raise TimeoutError("time budget exhausted, incomplete")
                try:
                    output, _ = job.communicate(timeout=0.1)
                    break
                except subprocess.TimeoutExpired:
                    continue
        finally:
            if job.poll() is None:
                job.kill()
                job.wait()
    return _answer(job.returncode, output)


def _answer(code, output):
    if code == 2 and output:
        raise ValueError(json.loads(output)["error"])
    if code or not output or len(output) > LIMIT:
        raise RuntimeError("worker failed or exhausted its budget, incomplete")
    return output


class LabServer(ThreadingHTTPServer):
    """Cap live socket handlers as well as expensive child processes."""

    def __init__(self, port, *, local_declarations=True, warm_play=False):
        self.closing = threading.Event()
        self.warm = WarmPlay() if warm_play else None
        self.local_declarations = local_declarations
        self.slots = threading.BoundedSemaphore(8)
        self.jobs = threading.BoundedSemaphore(1)
        # Only the single job holder mutates this cache. An evicted or copied
        # checkpoint can recover by replaying its prefix with field-verify.
        self.pauses = deque(maxlen=128)
        super().__init__(("127.0.0.1", port), Handler)

    def server_close(self):
        self.closing.set()
        super().server_close()
        if self.warm is not None:
            with self.jobs:
                self.warm.close()

    def process_request(self, request, client_address):
        if not self.slots.acquire(blocking=False):
            self.shutdown_request(request)
            return
        try:
            request.settimeout(5)
            super().process_request(request, client_address)
        except BaseException:
            self.slots.release()
            raise

    def process_request_thread(self, request, client_address):
        try:
            super().process_request_thread(request, client_address)
        finally:
            self.slots.release()


class Handler(BaseHTTPRequestHandler):
    def _reply(self, status, data, mime="application/json"):
        self.send_response(status)
        self.send_header("Content-Type", mime + "; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header(
            "Content-Security-Policy",
            "default-src 'self'; frame-ancestors 'none'; base-uri 'none'; "
            "object-src 'none'; form-action 'none'",
        )
        self.end_headers()
        self.wfile.write(data)

    def _error(self, status, message):
        self._reply(status, json.dumps({"error": message}).encode("ascii"))

    def _allowed(self):
        host = self.headers.get("Host")
        port = self.server.server_port
        return (
            len(self.headers.get_all("Host", [])) == 1
            and host in (f"127.0.0.1:{port}", f"localhost:{port}")
            and all(
                origin == f"http://{host}"
                for origin in self.headers.get_all("Origin", [])
            )
            and self.headers.get("Sec-Fetch-Site") in (None, "none", "same-origin")
        )

    def _gone(self):
        try:
            return self.server.closing.is_set() or bool(
                select.select([self.connection], [], [], 0)[0]
                and not self.connection.recv(1, socket.MSG_PEEK)
            )
        except ConnectionError:
            return True

    def _job(self, operation, data=b""):
        if not self.server.jobs.acquire(timeout=0.5):
            return self._error(429, "A computation is already in progress.")
        try:
            if self.server.closing.is_set():
                return self._error(503, "Server shutting down.")
            if (
                self.server.local_declarations
                and not data
                and operation in worker.DECLARATIONS
            ):
                # No submitted data and no cache. Keep the regular slot so a burst
                # cannot overlap interactive jobs. All POST routes stay supervised.
                return self._reply(200, worker.declaration(operation))
            pin = None
            if operation == "field-advance":
                request = decode(data)
                if "resume" in request:
                    pin = request.get("pin")
                    if (
                        set(request) != {"resume", "pin"}
                        or type(pin) is not str
                        or pin not in self.server.pauses
                        or type(request["resume"]) is not str
                    ):
                        raise ValueError(
                            "untrusted pause. Open the saved progress to verify it again."
                        )
                    data = request["resume"].encode("utf-8")
            quick = self.server.warm
            if quick and not quick.disabled and operation in ACTIONS and pin is None:
                output = _answer(*quick.run(
                    operation, data, time.monotonic() + TIMEOUT, self._gone, LIMIT
                ))
            else:
                output = execute(operation, data, pin=pin, cancelled=self._gone)
            if operation in ("field-advance", "field-verify"):
                progress = decode(output)
                if progress["status"] == "PAUSED":
                    digest = progress["sha256"]
                    if digest not in self.server.pauses:
                        self.server.pauses.append(digest)
            self._reply(200, output)
        except (InterruptedError, ConnectionError):
            return
        except ValueError as exc:
            self._error(422, str(exc))
        except (TimeoutError, RuntimeError) as exc:
            self._error(503, str(exc))
        finally:
            self.server.jobs.release()

    def do_GET(self):
        if not self._allowed():
            return self._error(403, "Local requests only.")
        if self.path in ASSETS:
            name, mime = ASSETS[self.path]
            return self._reply(200, (WEB / name).read_bytes(), mime)
        if self.path in (
            "/api/demos",
            "/api/graph",
            "/api/thermal-example",
            "/api/world-catalog",
            "/api/play-catalog",
            "/api/field-example",
            "/api/field-aqueous",
        ):
            return self._job(self.path.split("/")[-1])
        return self._error(404, "Unknown resource.")

    def do_POST(self):
        if not self._allowed() or self.headers.get("X-Vitriol") != "1":
            return self._error(403, "Local application requests only.")
        if self.path not in (
            "/api/run",
            "/api/replay",
            "/api/plan-run",
            "/api/plan-replay",
            "/api/sugar-run",
            "/api/sugar-replay",
            "/api/discover-run",
            "/api/discover-replay",
            "/api/formal-run",
            "/api/formal-replay",
            "/api/thermal-run",
            "/api/thermal-replay",
            "/api/field-acidity",
            "/api/bridge-run",
            "/api/bridge-replay",
            "/api/world-run",
            "/api/world-check",
            "/api/world-open",
            "/api/world-replay",
            "/api/field-run",
            "/api/field-advance",
            "/api/field-verify",
            "/api/field-transfers",
            "/api/field-integrals",
            "/api/field-bound",
            "/api/field-replay",
        ):
            return self._error(404, "Unknown operation.")
        if self.headers.get_content_type() != "application/json":
            return self._error(415, "JSON required.")
        sizes = self.headers.get_all("Content-Length", [])
        if (
            "Transfer-Encoding" in self.headers
            or len(sizes) != 1
            or len(sizes[0]) > 7
            or not sizes[0].isascii()
            or not sizes[0].isdecimal()
            or int(sizes[0]) > LIMIT
        ):
            return self._error(413, "Provide a body of at most one MiB.")
        size = int(sizes[0])
        body = self.rfile.read(size)
        if len(body) != size:
            return self._error(400, "Incomplete request.")
        return self._job(self.path.split("/")[-1], body)


def serve(port, *, warm_play=False):
    with LabServer(port, warm_play=warm_play) as server:
        print(
            f"SmartChem research workbench at http://127.0.0.1:{server.server_port}/",
            flush=True,
        )
        print(f"Simple mode at http://127.0.0.1:{server.server_port}/play", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
