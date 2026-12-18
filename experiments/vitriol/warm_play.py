"""Linux only. One private, single-threaded import process, no retained results.

The HTTP server sends an allowlisted operation and two anonymous files.
Only the limited child reads submitted bytes. EOF on the private control
channel cancels the child and ends the import process.
"""

import hashlib
import os
import select
import signal
import socket
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ACTIONS = frozenset(
    f"{name}-{mode}"
    for name in ("sugar", "discover", "plan")
    for mode in ("run", "replay")
)


class WarmPlay:
    """Owned by the server's single computation slot."""

    def __init__(self):
        if sys.platform != "linux" or not hasattr(os, "pidfd_open"):
            raise ValueError("warm play requires Linux pidfds. Use ordinary serve.")
        self.process = self.channel = None
        self.completed = 0
        self.disabled = False

    def _start(self):
        local, remote = socket.socketpair(socket.AF_UNIX, socket.SOCK_SEQPACKET)
        self.channel = local
        with remote:
            self.process = subprocess.Popen(
                [
                    sys.executable,
                    "-m",
                    "experiments.vitriol.warm_play",
                    str(remote.fileno()),
                ],
                stdin=subprocess.DEVNULL,
                stdout=subprocess.DEVNULL,
                pass_fds=(remote.fileno(),),
                start_new_session=True,
                env=dict(
                    os.environ,
                    OPENBLAS_NUM_THREADS="1",
                    MKL_NUM_THREADS="1",
                    OMP_NUM_THREADS="1",
                ),
            )

    def close(self):
        if self.channel is not None:
            self.channel.close()
            self.channel = None
        if self.process is not None:
            try:
                self.process.wait(timeout=1)
            except subprocess.TimeoutExpired:
                # Separate session. A blocked import must not defeat the deadline.
                try:
                    os.killpg(self.process.pid, signal.SIGKILL)
                except ProcessLookupError:
                    pass
                self.process.wait()
            self.process = None

    def run(self, operation, raw, deadline, cancelled, limit):
        if self.disabled or operation not in ACTIONS or len(raw) > limit:
            raise ValueError("unsupported warm request")
        try:
            if self.process is None:
                self._start()
            with (
                tempfile.TemporaryFile() as request,
                tempfile.TemporaryFile() as result,
            ):
                request.write(raw)
                request.seek(0)
                label = operation.encode("ascii")
                if socket.send_fds(
                    self.channel, [label], [request.fileno(), result.fileno()]
                ) != len(label):
                    raise RuntimeError("incomplete warm request")
                while True:
                    if cancelled():
                        raise InterruptedError("computation cancelled")
                    remaining = deadline - time.monotonic()
                    if remaining <= 0:
                        raise TimeoutError("time budget exhausted, incomplete")
                    if select.select([self.channel], [], [], min(remaining, 0.05))[0]:
                        break
                reply = self.channel.recv(2)
                if reply not in (b"\x00", b"\x02"):
                    raise RuntimeError(
                        "warm worker failed. Retry on the direct worker."
                    )
                result.seek(0)
                answer = result.read(limit + 1)
                if not answer or len(answer) > limit:
                    raise RuntimeError("invalid warm result size")
                if cancelled():
                    raise InterruptedError("computation cancelled")
                if time.monotonic() >= deadline:
                    raise TimeoutError("time budget exhausted, incomplete")
                self.completed += 1
                return reply[0], answer
        except (InterruptedError, TimeoutError):
            self.close()
            raise
        except (OSError, RuntimeError) as exc:
            self.close()
            self.disabled = True
            raise RuntimeError(
                "warm worker unavailable. Retry on the direct worker."
            ) from exc


def _sources():
    # Only the modules already imported from this checkout outlive a request.
    return {
        file: hashlib.sha256(Path(file).read_bytes()).digest()
        for name, module in tuple(sys.modules.items())
        if (name == "__main__" or name.split(".")[0] in ("smartchem", "experiments"))
        and (file := getattr(module, "__file__", None))
    }


def _one(channel, operation, files):
    from . import worker

    if len(os.listdir("/proc/self/task")) != 1:
        raise RuntimeError("warm worker cannot fork a multithreaded process")
    import ctypes

    # Parent death during registration is covered by the post-prctl PID check.
    # If Linux cannot install the death signal, do not start reading input.
    prctl = ctypes.CDLL(None).prctl
    parent = os.getpid()
    pid = os.fork()
    if not pid:
        code = 1
        try:
            if prctl(1, signal.SIGKILL, 0, 0, 0) != 0 or os.getppid() != parent:
                os._exit(1)
            channel.close()
            os.dup2(files[0], 0)
            os.dup2(files[1], 1)
            for fd in files:
                os.close(fd)
            sys.argv = [worker.__name__, operation]
            status = worker.entry()
            sys.stdout.flush()
            code = status
        finally:
            os._exit(code)
    try:
        watcher = os.pidfd_open(pid)
        try:
            ready, _, _ = select.select([channel, watcher], [], [], 60)
            if watcher in ready and channel not in ready:
                _, status = os.waitpid(pid, 0)
                pid = None
                return os.waitstatus_to_exitcode(status)
        finally:
            os.close(watcher)
    finally:
        if pid is not None:
            try:
                os.kill(pid, signal.SIGKILL)
            finally:
                os.waitpid(pid, 0)
    return 1


def _serve(channel):
    # No HTTP socket, application threads, user data or numerical work here.
    from . import worker

    worker.limit_resources(cpu=False)
    from . import core, field, instrument, world  # noqa: F401

    pins = _sources()
    while True:
        try:
            label, files, flags, _ = socket.recv_fds(channel, 32, 2)
        except ConnectionResetError:
            return
        try:
            if not label:
                return
            operation = label.decode("ascii")
            if (
                len(files) != 2
                or flags
                or operation not in ACTIONS
                or _sources() != pins
            ):
                return
            # The formula reader loads the structure library. Keep that cost
            # off the two-glass path. Import trusted code only, never a query.
            if (
                not operation.startswith("sugar-")
                and "smartchem.experiment" not in sys.modules
            ):
                from importlib import import_module

                import_module("smartchem.experiment")
                expanded = _sources()
                if not pins.items() <= expanded.items():
                    return
                pins = expanded
            code = _one(channel, operation, files)
            if code not in (0, 2) or _sources() != pins:
                return
            try:
                channel.sendall(bytes([code]))
            except (BrokenPipeError, ConnectionResetError):
                return
        finally:
            for fd in files:
                os.close(fd)


if __name__ == "__main__":
    with socket.socket(fileno=int(sys.argv[1])) as control:
        _serve(control)
