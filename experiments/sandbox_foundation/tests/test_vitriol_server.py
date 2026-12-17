"""Loopback controls and a real worker, including payloads larger than pipe buffers."""

from http.client import HTTPConnection
from threading import Thread

import pytest

from experiments.vitriol import core, server


@pytest.fixture(scope="module")
def local():
    with server.LabServer(0) as http:
        thread = Thread(target=http.serve_forever)
        thread.start()
        try:
            yield http
        finally:
            http.shutdown()
            thread.join()


def request(local, path, data=None, **headers):
    conn = HTTPConnection("127.0.0.1", local.server_port, timeout=75)
    try:
        conn.request("GET" if data is None else "POST", path, data, headers)
        response = conn.getresponse()
        return response.status, response.read()
    finally:
        conn.close()


def test_only_loopback_and_fixed_resources(local):
    assert local.server_address[0] == "127.0.0.1"
    for path in server.ASSETS:
        assert request(local, path)[0] == 200
    assert request(local, "/../core.py")[0] == 404
    assert request(local, "/", Host="elsewhere.invalid")[0] == 403
    assert request(local, "/", Origin="https://elsewhere.invalid")[0] == 403
    assert request(local, "/api/run", b"{}")[0] == 403
    assert request(local, "/api/run", b"{}", **{"X-Vitriol": "1"})[0] == 415


def test_refuse_oversize_and_unknown_operation(local):
    headers = {"Content-Type": "application/json", "X-Vitriol": "1"}
    assert (
        request(
            local,
            "/api/run",
            b"{}",
            **headers,
            **{"Content-Length": str(core.LIMIT + 1)},
        )[0]
        == 413
    )
    assert request(local, "/api/custom", b"{}", **headers)[0] == 404


def test_read_large_request_and_refuse_unknown_fields(local):
    headers = {"Content-Type": "application/json", "X-Vitriol": "1"}
    spec = core.demos()[0]["spec"]
    spec["schedule"][0]["n_steps"] = 2
    status, data = request(
        local, "/api/run", b" " * 150000 + core.encode(spec), **headers
    )
    assert status == 200, data
    assert core.decode(data)["spec"] == spec
    spec["provider"] = "unreviewed"
    assert request(local, "/api/run", core.encode(spec), **headers)[0] == 422


def test_cancel_and_timeout_do_not_issue_records(monkeypatch):
    with pytest.raises(InterruptedError):
        server.execute("run", b"{}", cancelled=lambda: True)
    monkeypatch.setattr(server, "TIMEOUT", 0)
    with pytest.raises(TimeoutError):
        server.execute("run", b"{}")


def test_interactive_graph_preserves_actual_work_and_incompleteness(monkeypatch):
    from experiments import vitriol_marked
    from experiments.vitriol import worker

    variants = worker.graphs()
    with_water, capped, dry, dry_capped = variants
    assert [len(v["routes"]) for v in variants] == [2, 1, 1, 1]
    assert with_water["search"]["work"] == 9
    assert capped["search"]["status"] == "INCOMPLETE"
    assert dry["search"]["status"] == "EXHAUSTED"
    assert dry_capped["search"]["status"] == "INCOMPLETE"
    assert with_water["routes"][0]["required"] != with_water["routes"][1]["required"]
    monkeypatch.setattr(vitriol_marked, "verify_search", lambda *_args, **_kw: False)
    with pytest.raises(ValueError, match="search"):
        worker.graphs()
