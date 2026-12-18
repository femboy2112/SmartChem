"""A valid declaration at the wrong admission boundary must be refused."""

from copy import deepcopy
from hashlib import sha256

import pytest

from experiments.vitriol import bridge, core, world


def _request():
    request = bridge.example()
    request["stock"]["amount"] = 4
    return request


def _halve(s):
    row = s["inventory"][-1]
    assert row == {"material": "bicarbonate", "at": 11, "amount": 0.005, "unit": "mol"}
    row["amount"] /= 2


def _inject(monkeypatch, stage, fault):
    admit = world._require
    calls = 0

    def wrong(s):
        nonlocal calls
        calls += 1
        if calls != stage:
            return admit(s)
        if fault == "late":
            reply = admit(s)
            _halve(s)
            return reply
        sibling = deepcopy(s) if fault == "swap" else s
        _halve(sibling)
        return admit(sibling)

    monkeypatch.setattr(world, "_require", wrong)


@pytest.mark.parametrize("stage", [1, 2])
@pytest.mark.parametrize("fault", ["swap", "mutate", "late"])
@pytest.mark.parametrize("operation", ["set_acid_stock", "infer_rates"])
def test_original_and_edited_admission_bind_every_row(
    monkeypatch, stage, fault, operation
):
    request = dict(_request(), operation=operation)
    before = core.encode(request)
    _inject(monkeypatch, stage, fault)
    with pytest.raises(ValueError, match="world admission"):
        bridge.run(request)
    assert core.encode(request) == before


@pytest.mark.parametrize("action", [world.compile_spec, world.run])
@pytest.mark.parametrize("fault", ["swap", "mutate", "late"])
def test_direct_world_rejects_sibling_before_solve(monkeypatch, action, fault):
    s = _request()["world"]
    before = core.encode(s)
    _inject(monkeypatch, 1, fault)
    monkeypatch.setattr(
        world.instrument, "_child", lambda *_: pytest.fail("started solve")
    )
    with pytest.raises(ValueError, match="world admission"):
        action(s)
    assert core.encode(s) == before


@pytest.mark.parametrize("target", ["formal", "dose", "wire_type"])
def test_original_request_precedes_every_delegation(monkeypatch, target):
    request = _request()
    before = core.encode(request)
    if target == "formal":
        formal = bridge._formal

        def amended(stock):
            stock["water"] += 1
            return formal(stock)

        monkeypatch.setattr(bridge, "_formal", amended)
    else:
        project = bridge._project

        def amended(req, formal):
            req["stock"]["amount"] = 5 if target == "dose" else 4.0
            return project(req, formal)

        monkeypatch.setattr(bridge, "_project", amended)
    with pytest.raises(ValueError, match="bridge request"):
        bridge.run(request)
    assert core.encode(request) == before


def test_both_declarations_are_legitimate_and_distinct():
    first = _request()
    second = deepcopy(first)
    _halve(second["world"])
    pins = set()
    for request in (first, second):
        raw = core.encode(request)
        result = bridge.run(request)
        checks = result["verification"]
        assert result["decision"] == "ADMITTED"
        assert checks["request_sha256"] == sha256(raw).hexdigest()
        assert core.encode(result["request"]) == core.encode(request) == raw
        assert result["world"]["inventory"][-1] == request["world"]["inventory"][-1]
        pins.add(checks["record_sha256"])
        assert bridge.replay(result, checks["record_sha256"]) == result
    assert len(pins) == 2


@pytest.mark.parametrize("route", ["compile", "stock"])
@pytest.mark.parametrize("field", ["native", "bindings", "quantities"])
def test_declaration_alone_cannot_authorize_a_changed_plan(monkeypatch, route, field):
    admit = world._require

    def damaged(s):
        decision, plan = admit(s)
        _, native, _, bindings, quantities = plan
        if field == "native":
            native["initial_mol"]["B"][11] /= 2
        elif field == "bindings":
            bindings["bicarbonate"]["targets"] = ["A"]
        else:
            quantities[-1]["exact_mol"] = "1/400"
        return decision, plan

    monkeypatch.setattr(world, "_require", damaged)
    with pytest.raises(ValueError, match="world admission"):
        if route == "compile":
            world.compile_spec(_request()["world"])
        else:
            bridge.run(_request())
