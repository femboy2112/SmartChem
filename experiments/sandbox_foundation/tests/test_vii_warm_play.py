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
        "schema": "vitriol-discover-plan/1", "direction": "from",
        "start": "acetic_acid",
        "steps": [{"path": "vitriol-bridge/1/transfer", "next": "hydronium"}],
    }


def send(port, operation, raw):
    with closing(HTTPConnection("127.0.0.1", port, timeout=90)) as conn:
        conn.request("POST", "/api/" + operation, raw,
                     {"Content-Type": "application/json", "X-Vitriol": "1"})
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
            assert send(lab.server_port, "sugar-run", b"x" * (core.LIMIT + 1))[0] == 413
            assert send(lab.server_port, "sugar-shell", b"{}")[0] == 404
            assert lab.warm.completed == 12
        finally:
            lab.shutdown()
            thread.join()
