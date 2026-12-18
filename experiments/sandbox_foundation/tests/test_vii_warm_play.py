"""Independent comparisons at the browser's raw-byte boundary."""

import json
import os
import sys
from contextlib import closing
from http.client import HTTPConnection
from threading import Thread

import pytest

from experiments.vitriol import core, server, sugar

pytestmark = pytest.mark.skipif(
    sys.platform != "linux" or not hasattr(os, "pidfd_open"),
    reason="optional Linux pidfd supervisor",
)


def test_opt_in():
    with server.LabServer(0) as normal:
        assert normal.warm is None
    with server.LabServer(0, warm_play=True) as quick:
        assert quick.warm is not None


def path():
    return {
        "schema": "vitriol-discover-plan/1",
        "direction": "from",
        "start": "acetic_acid",
        "steps": [{"path": "vitriol-bridge/1/transfer", "next": "hydronium"}],
    }


def send(port, operation, raw):
    with closing(HTTPConnection("127.0.0.1", port, timeout=90)) as conn:
        conn.request(
            "POST",
            "/api/" + operation,
            raw,
            {"Content-Type": "application/json", "X-Vitriol": "1"},
        )
        reply = conn.getresponse()
        return reply.status, reply.read()


def test_post_bytes_and_errors():
    with server.LabServer(0, warm_play=True) as lab:
        thread = Thread(target=lab.serve_forever, daemon=True)
        thread.start()
        try:
            for action, question in (
                ("sugar", sugar.example()),
                ("discover", {"schema": "vitriol-discover/1", "query": "CH3CoOH"}),
                ("plan", path()),
            ):
                raw = core.encode(question)
                for operation in (action + "-run", action + "-replay"):
                    direct = server.execute(operation, raw)
                    assert send(lab.server_port, operation, raw) == (200, direct)
                    raw = direct
                forged = core.decode(raw)
                forged["result"]["changed"] = True
                checks = forged["verification"]
                del checks["record_sha256"]
                checks["record_sha256"] = core._sha(core.encode(forged))
                for bad in (core.encode(forged), b'{"x":0,"x":0}'):
                    status, data = send(lab.server_port, operation, bad)
                    assert status == 422
                    with pytest.raises(ValueError) as refused:
                        server.execute(operation, bad)
                    assert json.loads(data)["error"] == str(refused.value)
            # The server must reject an excessive declaration *before*
            # reading a body. Sending one races its close with sendall.
            with closing(
                HTTPConnection("127.0.0.1", lab.server_port, timeout=5)
            ) as conn:
                conn.request(
                    "POST",
                    "/api/sugar-run",
                    headers={
                        "Content-Type": "application/json",
                        "Content-Length": str(core.LIMIT + 1),
                        "X-Vitriol": "1",
                    },
                )
                assert conn.getresponse().status == 413
            assert send(lab.server_port, "sugar-shell", b"{}")[0] == 404
            assert lab.warm.completed == 12
        finally:
            lab.shutdown()
            thread.join()


def test_deadline_cancellation_reap_and_reuse():
    from time import monotonic

    with server.LabServer(0, warm_play=True) as lab:
        quick = lab.warm
        data = core.encode(sugar.example())

        def ask(cancel=lambda: False, budget=60):
            return quick.run(
                "sugar-run", data, monotonic() + budget, cancel, core.LIMIT
            )

        expected = (0, core.encode(sugar.run(sugar.example())))
        assert ask() == expected
        job = quick.process
        with pytest.raises(InterruptedError):
            ask(lambda: True)
        assert job.returncode is not None and quick.process is None
        assert ask() == expected
        job = quick.process
        with pytest.raises(TimeoutError):
            ask(budget=-1)
        assert job.returncode is not None and quick.process is None
        assert ask() == expected
        job = quick.process
    assert job.returncode is not None


def test_crash_disables_warm_path_and_preserves_next_http_request():
    with server.LabServer(0, warm_play=True) as lab:
        thread = Thread(target=lab.serve_forever, daemon=True)
        thread.start()
        try:

            def ask():
                return send(lab.server_port, "sugar-run", core.encode(sugar.example()))

            expected = (200, core.encode(sugar.run(sugar.example())))
            assert ask() == expected
            lab.warm.process.kill()
            lab.warm.process.wait(5)
            assert ask()[0] == 503
            assert lab.warm.disabled
            assert ask() == expected
            assert lab.warm.completed == 1
        finally:
            lab.shutdown()
            thread.join()


def test_connection_reset_is_a_disconnect(monkeypatch):
    from threading import Event
    from types import SimpleNamespace

    def reset(*args):
        raise ConnectionResetError()

    peer = SimpleNamespace(
        connection=SimpleNamespace(recv=reset),
        server=SimpleNamespace(closing=Event()),
    )
    monkeypatch.setattr(server.select, "select", lambda *args: ([1], [], []))
    assert server.Handler._gone(peer)
