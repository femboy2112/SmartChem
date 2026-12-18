"""Two Linux lifecycle controls for the optional Playground import supervisor.

Run from an extracted, trusted checkout with the ordinary SmartChem dependencies.
For example, with this file at $probe and a revision at $ref:

    rev=$(git rev-parse "$ref^{commit}")
    dest=$(mktemp -d)
    git archive "$rev" smartchem experiments | tar xf - -C "$dest"
    (cd "$dest" && OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 OMP_NUM_THREADS=1 \
        python -B "$probe" "$rev")

The revision is a caller-supplied coordinate. The report also hashes the actual
imported sources. Both tests are expected to fail on 4c9aac4. Exit 1 indicates
an observed lifecycle gap. Exceptions indicate an invalid or incomplete probe.
No remote service or downloaded fixture is needed.
"""

import ctypes
import hashlib
import json
import os
import platform
import select
import signal
import socket
import sys
import threading
import time
from pathlib import Path
from unittest.mock import patch

ROOT = Path.cwd()
sys.path.insert(0, str(ROOT))
from experiments.vitriol import server, warm_play, worker


def pins():
    files = [Path(m.__file__).resolve() for m in (server, warm_play, worker)]
    return {
        str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest()
        for p in files
    }


def require(ok, why):
    if not ok:
        raise RuntimeError(why)


def killed_supervisor():
    # Adopt descendants for a bounded check and cleanup, even on the buggy tree.
    # PR_SET_CHILD_SUBREAPER only affects this standalone test process.
    libc = ctypes.CDLL(None, use_errno=True)
    if libc.prctl(36, 1, 0, 0, 0):
        raise OSError(ctypes.get_errno(), "PR_SET_CHILD_SUBREAPER failed")
    r, w = os.pipe()
    local, peer = socket.socketpair(socket.AF_UNIX, socket.SOCK_SEQPACKET)

    def sleeper():
        os.write(w, str(os.getpid()).encode("ascii"))
        time.sleep(12)
        return 0

    supervisor = os.fork()
    if not supervisor:
        try:
            local.close()
            os.close(r)
            worker.entry = sleeper
            files = [os.open(os.devnull, mode) for mode in (os.O_RDONLY, os.O_WRONLY)]
            warm_play._one(peer, "sugar-run", files)
        finally:
            os._exit(1)

    peer.close()
    os.close(w)
    try:
        require(select.select([r], [], [], 5)[0], "sleeper did not start")
        child = int(os.read(r, 64))
    finally:
        os.close(r)
        os.kill(supervisor, signal.SIGKILL)
        _, status = os.waitpid(supervisor, 0)
    # The submitted worker is now a child of this process. A zombie also has
    # a pidfd. Never signal a worker after it has been reaped.
    try:
        local.settimeout(2)
        eof = local.recv(1) == b""
        watcher = os.pidfd_open(child)
        try:
            exited = bool(select.select([watcher], [], [], 1.0)[0])
        finally:
            os.close(watcher)
    finally:
        local.close()
        pid, state = os.waitpid(child, os.WNOHANG)
        cleanup = pid == 0
        if cleanup:
            os.kill(child, signal.SIGKILL)
            pid, state = os.waitpid(child, 0)
    require(pid == child, "wrong child reaped")
    require(os.waitstatus_to_exitcode(status) == -signal.SIGKILL, "supervisor survived")
    return {
        "supervisor_pid": supervisor,
        "supervisor_returncode": os.waitstatus_to_exitcode(status),
        "channel_eof": eof,
        "child_pid": child,
        "child_exited_within_1s": exited,
        "probe_kill_needed": cleanup,
        "reaped_pid": pid,
        "child_returncode": os.waitstatus_to_exitcode(state),
        "passed": eof and exited and not cleanup and state != 0,
    }


def late_body():
    # Establish a real pending handler before shutdown. Replace both computation
    # paths with sentinels so a late request cannot actually leak a supervisor.
    arrived = threading.Event()
    calls = []

    class Handler(server.Handler):
        def do_POST(self):
            arrived.set()
            super().do_POST()

        def log_message(self, *args):
            pass

    def direct(*args, **kwargs):
        calls.append("direct")
        return b"{}"

    def warm(*args, **kwargs):
        calls.append("warm")
        return 0, b"{}"

    lab = server.LabServer(0, warm_play=True)
    lab.RequestHandlerClass = Handler
    thread = threading.Thread(target=lab.serve_forever, args=(0.02,))
    thread.start()
    closed = False
    try:
        with (
            patch.object(server, "execute", direct),
            patch.object(lab.warm, "run", warm),
            socket.create_connection(lab.server_address, timeout=4) as client,
        ):
            client.sendall(
                (
                    f"POST /api/sugar-run HTTP/1.1\r\nHost: 127.0.0.1:{lab.server_port}\r\n"
                    "Content-Length: 2\r\nContent-Type: application/json\r\n"
                    "X-Vitriol: 1\r\n\r\n"
                ).encode("ascii")
            )
            require(arrived.wait(timeout=2), "handler did not start")
            lab.shutdown()
            thread.join()
            lab.server_close()
            closed = True
            require(not calls, "premature dispatch before body")
            try:
                client.sendall(b"{}")
                response = client.makefile("rb")
                with response:
                    reply = response.readline(256).decode("ascii").strip()
            except ConnectionError:
                reply = ""
    finally:
        if not closed:
            lab.shutdown()
            thread.join()
            lab.server_close()
    return {
        "handler_started_before_close": arrived.is_set(),
        "status_line_after_close": reply or "socket closed",
        "dispatched_after_close": calls,
        "passed": not calls and (not reply or reply.split()[1] == "503"),
    }


def main():
    require(sys.platform == "linux", "Linux only")
    require(len(sys.argv) == 2, "supply checkout commit")
    require(len(os.listdir("/proc/self/task")) == 1, "use one numerical thread")
    report = {
        "checkout": sys.argv[1],
        "python": sys.version,
        "platform": platform.platform(),
        "probe_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        "source_sha256": pins(),
        "supervisor_death": killed_supervisor(),
        "late_request": late_body(),
    }
    require(report["source_sha256"] == pins(), "changed sources")
    report["passed"] = (
        report["supervisor_death"]["passed"] and report["late_request"]["passed"]
    )
    print(json.dumps(report, indent=2))
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    sys.exit(main())
