"""Real worker, HTTP, and CLI controls on the three Playground projections."""

import json
import subprocess
import sys
from http.client import HTTPConnection
from threading import Thread

import pytest

from experiments.vitriol import core, discover, discover_plan, server, sugar


def _lookup(query):
    return {"schema": "vitriol-discover/1", "query": query}


def _path():
    return {
        "schema": "vitriol-discover-plan/1",
        "direction": "from",
        "start": "acetic_acid",
        "steps": [
            {"path": "vitriol-bridge/1/transfer", "next": "hydronium"},
            {"path": "smartchem.research/proton-transfer-v1/accept", "next": "carbonic"},
        ],
    }


def _cli(*args, data=b""):
    return subprocess.run(
        [sys.executable, "-m", "experiments.vitriol", *args],
        input=data, capture_output=True, timeout=90, check=True,
    ).stdout


def _post(srv, op, raw, *, headers=True):
    req = HTTPConnection(*srv.server_address, timeout=75)
    h = {"Content-Type": "application/json"}
    if headers:
        h["X-Vitriol"] = "1"
    req.request("POST", "/api/" + op, raw, h)
    resp = req.getresponse()
    result = resp.status, resp.read()
    req.close()
    return result


@pytest.fixture(scope="module")
def live():
    with server.LabServer(0) as service:
        t = Thread(target=service.serve_forever)
        t.start()
        try:
            yield service
        finally:
            service.shutdown()
            t.join()


def test_catalog_same_worker_and_public_http(live):
    client = HTTPConnection(*live.server_address, timeout=75)
    client.request("GET", "/api/play-catalog")
    response = client.getresponse()
    assert response.status == 200
    data = response.read()
    client.close()
    assert data + b"\n" == _cli("play-catalog")
    assert json.loads(data) == {"paths": discover.catalog(), "sugar": sugar.catalog()}


@pytest.mark.parametrize("name,spec,authority", [
    ("sugar", {**sugar.example(), "steps":[
        {"op":"temperature", "value":50}, {"op":"temperature", "value":10},
        {"op":"separate", "keep":"crystals"}, {"op":"water", "value":10},
    ]}, sugar),
    ("discover", _lookup("C6H12O6"), discover),
    ("plan", _path(), discover_plan),
])
def test_independent_wire_and_failed_replay(live, name, spec, authority):
    run, replay = name+"-run", name+"-replay"
    raw = core.encode(spec)
    record = authority.run(spec)
    expected = core.encode(record)
    pin = record["verification"]["record_sha256"]
    assert _post(live, run, raw, headers=False)[0] == 403
    assert _post(live, run, raw) == (200, expected)
    assert _cli(run, "-", data=raw) == expected + b"\n"
    assert _cli(replay, "-", "--pin", pin, data=expected) == expected + b"\n"
    assert _post(live, replay, expected) == (200, expected)
    assert _post(live, run, b'{"schema":"duplicate",'+raw[1:])[0] == 422
    with pytest.raises(ValueError):
        server.execute(replay, expected, pin="0"*64)
    record["verification"]["empirical"] = "VERIFIED"
    record["verification"].pop("record_sha256")
    record["verification"]["record_sha256"] = core._sha(core.encode(record))
    assert _post(live, replay, core.encode(record))[0] == 422


@pytest.mark.parametrize("formula,counts", [
    ("C6H12O6", {"C":6, "H":12, "O":6}),
    ("Ca(OH)2", {"Ca":1, "O":2, "H":2}),
    ("formula:O", {"O":1}), ("Co", {"Co":1}), ("CO", {"C":1,"O":1}),
])
def test_unfamiliar_formula_supplies_no_path_or_model(formula, counts):
    record = discover.run(_lookup(formula))
    r = record["result"]
    assert r["status"] == "UNKNOWN" and r["matches"] == r["paths"] == []
    assert r["composition"]["atoms"] == counts
    assert record["verification"]["mechanism"] == "NO_MODEL"
    r["composition"]["atoms"] = {}
    with pytest.raises(ValueError):
        discover.replay(record)


def test_structure_symbol_kept_separate_from_formula():
    water = discover.run(_lookup("smiles:O"))["result"]
    assert water["matches"] == ["water"] and "composition" not in water
    assert "composition" not in discover.run(_lookup("name:O"))["result"]


def test_foreign_operation(live):
    for raw in ({"op":"temperature","value":21}, {"op":"water","value":True}, {"op":"evaluate","value":"pass"}):
        assert _post(live, "sugar-run", core.encode({**sugar.example(), "steps":[raw]}))[0] == 422
    assert _post(live, "sugar-run", core.encode(_lookup("water")))[0] == 422
    assert _post(live, "plan-run", core.encode(sugar.example()))[0] == 422
