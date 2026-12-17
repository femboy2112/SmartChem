"""Cross-family admission and source-bound experiment builder tests."""

import pytest

from experiments.vitriol import core


def scene():
    return {
        "schema": "vitriol-world/1",
        "family": "acetate",
        "model": "acetate-davies",
        "observe": "all-samples",
        "uncertainty": "unknown",
        "temperature_K": 298.15,
        "inventory": [
            {"material": "bicarbonate", "at": 3, "amount": 2000, "unit": "umol"},
            {"material": "acid", "at": 0, "amount": 1.5, "unit": "mmol"},
            {"material": "acid", "at": 1, "amount": 0.0001, "unit": "mol"},
        ],
        "system": {
            "nx": 2,
            "ny": 2,
            "cell_volume_L": 0.5,
            "scheme": "strang",
            "dt_s": 0.5,
            "conductance_L_s": {"A": 0.05, "B": 0.05},
            "reactive_cells": [],
            "forward_s": 0,
            "reverse_s": 0,
            "dissolution_s": 0,
            "walls": [[0, 2]],
            "valves": [[1, 3]],
            "inlet_mol_s": [0] * 4,
            "outlet_L_s": [0] * 4,
        },
        "schedule": [{"steps": 1, "open": []}, {"steps": 2, "open": [[1, 3]]}],
    }


def test_independent_stock_projection():
    from experiments.vitriol import instrument, world

    w = scene()
    native = world.compile_spec(w)
    assert native["initial_mol"] == {
        "A": [0.0015, 0.0001, 0, 0],
        "B": [0, 0, 0, 0.002],
        "S": [0] * 4,
    }
    rec = world.run(w)
    assert rec["record"] == instrument.run(native)
    assert (
        world.replay(rec, expected_sha256=rec["verification"]["record_sha256"]) == rec
    )
    w["inventory"][1].update(amount=1500, unit="umol")
    assert core.encode(native) == core.encode(world.compile_spec(w))
    alt = world.run(w)
    assert rec["record"] == alt["record"]
    assert rec["verification"]["record_sha256"] != alt["verification"]["record_sha256"]
    with pytest.raises(ValueError):
        world.replay(alt, expected_sha256=rec["verification"]["record_sha256"])


@pytest.mark.parametrize("family", ["calcite", "exchange", "tracer", "acetate"])
def test_catalog_lowers_without_dropping_observations(family):
    from experiments.vitriol import instrument, world

    descriptor = world.catalog()["families"][family]
    w = descriptor["example"]
    assert w == world.example(family)
    assert world.check(w).accepted
    compiled = world.compile_spec(w)
    actual = world.run(w)
    assert core.encode(actual["record"]) == core.encode(instrument.run(compiled))
    assert actual["verification"]["empirical"] == "UNVERIFIED"
    assert actual["verification"]["uncertainty"] == "UNKNOWN"
    assert [d["stage"] for d in actual["verification"]["decisions"]] == [
        "schema",
        "identity",
        "admission",
        "solve",
    ]
    if family == "exchange":
        n = {i["species"]: i["amount_mol"] for i in compiled["initial"]}
        assert n["HCO3-"] == n["Na+"] > 0
        assert actual["verification"]["bindings"]["bicarbonate"]["elements"] == {
            "Na": 1,
            "H": 1,
            "C": 1,
            "O": 3,
        }
    if family == "calcite":
        assert all(i["compartment"] == "cell" for i in compiled["initial"])
        assert compiled["initial"][0]["phase"] == "solid"


def test_exact_geometry_is_distinct_from_native_solver():
    from experiments.vitriol import world

    w = scene()
    s = w["system"]
    del s["cell_volume_L"], s["conductance_L_s"]
    s.update(edge_m=0.1, thickness_m=0.05, diffusivity_m2_s={"A": 0.001, "B": 0.001})
    direct = world.compile_spec(scene())
    assert world.compile_spec(w) == direct
    record = world.run(w)
    assert record["verification"]["geometry"]["face_area_m2"] == 0.005
    assert (
        record["verification"]["native_record_sha256"]
        == record["record"]["verification"]["record_sha256"]
    )
    s["diffusivity_m2_s"]["A"] = 0.00099
    assert not world.check(w).accepted
    s["diffusivity_m2_s"]["A"] = 0.001
    s["cell_volume_L"] = 0.5
    assert not world.check(w).accepted


@pytest.mark.parametrize(
    "stage,modify",
    [
        ("schema", lambda w: w.update(execute="shell")),
        ("schema", lambda w: w.update(inventory=w["inventory"] * 40)),
        ("schema", lambda w: w.update(inventory="")),
        ("schema", lambda w: w["inventory"][0].update(unit="kg")),
        ("schema", lambda w: w["inventory"][0].update(amount=True)),
        ("schema", lambda w: w["inventory"][0].update(amount=float("inf"))),
        ("schema", lambda w: w["inventory"][0].update(moles=2)),
        ("identity", lambda w: w["inventory"].append(dict(w["inventory"][1]))),
        ("identity", lambda w: w["inventory"][0].update(material="water18")),
        ("identity", lambda w: w["inventory"][0].update(material=[])),
        ("identity", lambda w: w["inventory"][0].update(amount=5e-324)),
        ("identity", lambda w: w["inventory"][0].update(at=True)),
        ("identity", lambda w: w["inventory"][0].update(at=-1)),
        ("identity", lambda w: w["inventory"][0].update(at=4)),
        ("identity", lambda w: w.update(family="formal")),
        ("admission", lambda w: w.update(model="tracer")),
        ("admission", lambda w: w.update(model=[])),
        ("admission", lambda w: w.update(observe="endpoints")),
        ("admission", lambda w: w.update(uncertainty="measured")),
        ("admission", lambda w: w["system"].update(initial_mol={"B": [0] * 4})),
        ("admission", lambda w: w["inventory"][0].update(amount=12500.1)),
        ("admission", lambda w: w["schedule"][0].update(open=[[1, 3], [1, 3]])),
        ("admission", lambda w: w["system"].update(forward_s=0.2)),
    ],
)
def test_stage_specific_refusal(stage, modify):
    from experiments.vitriol import world

    w = scene()
    modify(w)
    admission = world.check(w)
    assert not admission.accepted
    assert admission.decisions[-1].stage == stage
    assert admission.decisions[-1].status == "REFUSED"
    assert admission.target_schema is None
    with pytest.raises(ValueError, match=stage):
        world.run(w)


def test_no_bypass_at_solve(monkeypatch):
    from experiments.vitriol import world

    def fail(spec):
        raise ArithmeticError("synthetic nonconvergence")

    monkeypatch.setattr(world.instrument, "run", fail)
    assert world.check(scene()).accepted
    with pytest.raises(ValueError, match="solve refused"):
        world.run(scene())


def test_duplicate_empties_and_rehashed_claims():
    from experiments.vitriol import world

    w = scene()
    w["inventory"] = []
    rec = world.run(w)
    assert all(
        frame["totals_mol"]["A"] == 0 for frame in rec["record"]["result"]["frames"]
    )
    rec["verification"]["empirical"] = "VERIFIED"
    del rec["verification"]["record_sha256"]
    rec["verification"]["record_sha256"] = core._sha(core.encode(rec))
    with pytest.raises(ValueError, match="mismatch"):
        world.replay(rec)
    calcite = world.example("calcite")
    calcite["inventory"].pop()
    assert not world.check(calcite).accepted


def test_world_worker_projection_and_round_trip():
    from experiments.vitriol import server, world

    w = scene()
    raw = core.encode(w)
    rec = world.run(w)
    encoded = core.encode(rec)
    assert server.execute("world-run", raw) == encoded
    assert server.execute("world-check", raw) == core.encode(world.check(w).report())
    assert (
        server.execute(
            "world-replay", encoded, pin=rec["verification"]["record_sha256"]
        )
        == encoded
    )
    assert server.execute("world-open", encoded) == core.encode(rec["record"])
    with pytest.raises(ValueError, match="duplicate"):
        server.execute("world-run", b'{"uncertainty":"measured",' + raw[1:])
    with pytest.raises(ValueError, match="pin"):
        server.execute("world-open", encoded, pin="0" * 64)


def test_wire_accepts_exact_decimal_equivalence_only():
    from experiments.vitriol import world

    equal = world.decode(b'{"x":1.00,"y":1e+0,"z":0.0100}')
    assert equal == {"x": 1.0, "y": 1.0, "z": 0.01}
    for value in (
        b"100000.000000000001",
        b"1.000000000000000001",
        b"298.15000000000000001",
        b"0.00999999999999999999",
        b"1e-400",
        b"1e309",
        b"0." + b"0" * 140,
    ):
        with pytest.raises(ValueError):
            world.decode(b'{"x":' + value + b"}")
