"""Exact initial concentration and nested native dispatcher fault tests."""

from copy import deepcopy
from fractions import Fraction as F
from hashlib import sha256
from math import nextafter

import pytest

from experiments.vitriol import bridge, core, field, geometry, instrument, world


def _liquid(model="acetate-ideal", volume=1):
    s = instrument.aqueous_example()
    s.update(
        model=model,
        nx=2,
        ny=1,
        cell_volume_L=volume,
        initial_mol={"A": [0.001, 0.0], "B": [0.0, 0.001], "S": [0.0, 0.0]},
        walls=[],
        valves=[],
        inlet_mol_s=[0, 0],
        outlet_L_s=[0, 0],
        stages=[{"steps": 1, "open": []}],
    )
    return s


def _shape(s, thickness):
    request = geometry.example()
    request.update(
        thickness_m=thickness,
        diffusivity_m2_s={"A": 0.001, "B": 0.001},
        field={
            k: v for k, v in s.items() if k not in ("cell_volume_L", "conductance_L_s")
        },
    )
    return request


def _world(s):
    w = world.example("acetate")
    w.update(
        model=s["model"],
        system={k: s[k] for k in w["system"]},
        inventory=[
            {"at": i, "amount": s["initial_mol"][k][i], "unit": "mol", "material": name}
            for i, (k, name) in enumerate([("A", "acid"), ("B", "bicarbonate")])
        ],
        schedule=s["stages"],
    )
    return w


@pytest.mark.parametrize("model", ["acetate-ideal", "acetate-davies"])
@pytest.mark.parametrize("key,index", [("A", 0), ("B", 1)])
def test_round_up_cannot_expand_liquid_domain(model, key, index):
    s = _liquid(model, 0.1)
    excess = nextafter(0.0025, 1)
    assert 40 * F(str(excess)) > F(1, 10) and 0.025 * s["cell_volume_L"] == excess
    s["initial_mol"][key][index] = excess
    assert not world.check(_world(s)).accepted
    with pytest.raises(ValueError, match="0.025"):
        instrument.run(world.decode(core.encode(s)))


@pytest.mark.parametrize("volume,amount", [(0.1, 0.0025), (0.142, 0.00355), (2, 0.05)])
def test_exact_boundary_through_stock_and_native(volume, amount):
    s = _liquid(volume=volume)
    s["initial_mol"]["A"][0] = amount
    s["initial_mol"]["B"][1] = amount
    assert 40 * F(str(amount)) == F(str(volume))
    request = bridge.example()
    request["world"] = _world(s)
    request["stock"].update(amount=amount, unit="mol")
    draft = bridge.run(request)["world"]
    assert core.encode(world.compile_spec(draft)) == core.encode(s)
    projected = world.run(draft)
    assert projected["record"] == instrument.run(s)
    request["stock"]["amount"] = nextafter(amount, 1)
    with pytest.raises(ValueError):
        bridge.run(request)


def test_geometric_rounding_cannot_admit_excess():
    s = _liquid()
    amount = 0.0027000000000000006
    s["initial_mol"]["A"][0] = amount
    g = _shape(s, 0.010800000000000002)
    volume = 10 * F(str(g["thickness_m"]))
    assert volume < F(str(amount)) * 40 <= F(str(float(volume)))
    with pytest.raises(ValueError, match="0.025"):
        geometry.compile_spec(g)
    g["field"]["initial_mol"]["A"][0] = nextafter(amount, 0)
    assert geometry.run(g)["verification"]["empirical"] == "UNVERIFIED"


@pytest.mark.parametrize(
    "target", ["liquid", "world", "dimensional-tracer", "dimensional-liquid"]
)
@pytest.mark.parametrize("mutate", [False, True])
def test_reject_valid_sibling_even_under_equal_global_totals(
    monkeypatch, target, mutate
):
    s = _liquid()
    if target == "dimensional-tracer":
        s["model"] = "tracer"
    if target.startswith("dimensional"):
        module, run, request = instrument, geometry.run, _shape(s, 0.1)
    elif target == "world":
        module, run, request = field, world.run, _world(s)
    else:
        module, run, request = field, instrument.run, s
    true_run = module.run

    def sibling(spec):
        wrong = spec if mutate else deepcopy(spec)
        wrong["initial_mol"]["A"].reverse()
        return true_run(wrong)

    monkeypatch.setattr(module, "run", sibling)
    with pytest.raises(ValueError, match="native child"):
        run(request)


@pytest.mark.parametrize(
    "key,value",
    [
        ("source_sha256", "f" * 64),
        ("spec_sha256", "0" * 64),
        ("empirical", "MEASURED"),
        ("uncertainty", "ZERO"),
        ("disposition", "MEASURED"),
        ("result", None),
    ],
)
def test_reject_misbound_or_damaged_child(monkeypatch, key, value):
    s = _liquid()
    record = field.run({**s, "model": "tracer"})
    if key == "result":
        record["result"]["frames"][0]["time_s"] = 123
    else:
        checks = record["verification"]
        checks[key] = value
        del checks["record_sha256"]
        checks["record_sha256"] = sha256(core.encode(record)).hexdigest()
    monkeypatch.setattr(field, "run", lambda spec: record)
    with pytest.raises(ValueError, match="native child"):
        instrument.run(s)
