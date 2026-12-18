"""Independent one-cell and imported-decimal controls for the world compiler."""

from __future__ import annotations

from copy import deepcopy
from fractions import Fraction
from hashlib import sha256
from math import nextafter

import pytest

from experiments.vitriol import core, server, world


def _cell():
    return {
        "schema": "vitriol-world/1",
        "family": "tracer",
        "model": "tracer",
        "observe": "all-samples",
        "uncertainty": "unknown",
        "temperature_K": 298.15,
        "inventory": [{"material": "A", "at": 0, "amount": 1.0, "unit": "mmol"}],
        "system": {
            "nx": 1,
            "ny": 1,
            "cell_volume_L": 1,
            "scheme": "monolithic",
            "dt_s": 1,
            "conductance_L_s": {"A": 0, "B": 0},
            "reactive_cells": [],
            "forward_s": 0,
            "reverse_s": 0,
            "dissolution_s": 0,
            "walls": [],
            "valves": [],
            "inlet_mol_s": [0],
            "outlet_L_s": [0],
        },
        "schedule": [{"steps": 1, "open": []}],
    }


def _rehash(record):
    record["verification"].pop("record_sha256")
    record["verification"]["record_sha256"] = sha256(core.encode(record)).hexdigest()


def test_equivalent_units_exact_signed_residual_and_separate_pins():
    source = _cell()
    baseline = world.run(source)
    pin = baseline["verification"]["record_sha256"]
    for unit, amount in (("umol", 1000), ("mol", 0.001)):
        alt = deepcopy(source)
        alt["inventory"][0].update(unit=unit, amount=amount)
        record = world.run(alt)
        assert core.encode(record["record"]) == core.encode(baseline["record"])
        assert record["verification"]["record_sha256"] != pin
        with pytest.raises(ValueError):
            world.replay(record, expected_sha256=pin)
        (entry,) = record["verification"]["amount_projection"]
        declared = Fraction(1, 1000)
        assert Fraction(entry["exact_mol"]) == declared
        assert (
            Fraction(entry["binary64_error_mol"])
            == Fraction.from_float(0.001) - declared
        )
    source["inventory"][0]["unit"] = "umol"
    assert world.compile_spec(source)["initial_mol"]["A"] == [1e-6]


def test_rounded_native_limit_cannot_admit_excess_exact_concentration():
    spec = _cell()
    spec.update(family="acetate", model="acetate-ideal")
    spec["system"].pop("cell_volume_L")
    spec["system"].pop("conductance_L_s")
    spec["system"].update(
        edge_m=0.1,
        thickness_m=0.02,
        diffusivity_m2_s={"A": 0.0002, "B": 0.0002},
    )
    row = spec["inventory"][0]
    row.update(material="acid", unit="mol", amount=0.005)
    # V = 1000 * (1/10)^2 * (1/50) L and c = (1/200)/(1/5) M.
    native = world.compile_spec(spec)
    assert native["cell_volume_L"] == 0.2
    assert native["conductance_L_s"] == {"A": 0.004, "B": 0.004}
    row["amount"] = nextafter(0.005, 1.0)
    assert row["amount"] == 0.025 * native["cell_volume_L"]
    assert Fraction(str(row["amount"])) * 5 > Fraction(1, 40)
    assert not world.check(spec).accepted


@pytest.mark.parametrize(
    "edit",
    [
        {"unit": "mL"},
        {"unit": "µmol"},
        {"unit": "MMOL"},
        {"at": False},
        {"amount": True},
        {"amount": -1},
        {"material": "A/R18"},
        {"identity": "formula:H2O"},
        {"phase": "aqueous"},
    ],
)
def test_row_rejects_aliases_and_external_authority(edit):
    source = _cell()
    source["inventory"][0].update(edit)
    assert not world.check(source).accepted
    with pytest.raises(ValueError):
        world.compile_spec(source)


def test_sparse_absence_and_family_authority():
    source = _cell()
    source["inventory"] = []
    assert world.compile_spec(source)["initial_mol"] == {k: [0] for k in "ABS"}
    for extra in (
        {"observe": []},
        {"uncertainty": "measured"},
        {"empirical": "VERIFIED"},
        {"provider": "vitriol-formal/1"},
        {"model": "acetate-ideal"},
    ):
        assert not world.check({**source, **extra}).accepted
    source.update(family="acetate", model="acetate-ideal")
    source["system"]["forward_s"] = 0.1
    assert not world.check(source).accepted
    source = world.example("calcite")
    source["inventory"] = [r for r in source["inventory"] if r["material"] != "water"]
    assert not world.check(source).accepted
    source = world.example("exchange")
    row = next(r for r in source["inventory"] if r["material"] == "bicarbonate")
    row["at"] = "A"
    assert not world.check(source).accepted


@pytest.mark.parametrize(
    ("field", "token"),
    [
        ("amount", b"100000.000000000001"),
        ("amount", b"0.00999999999999999999"),
        ("temperature_K", b"298.15000000000000001"),
    ],
)
def test_raw_decimal_must_not_cross_admission_boundary(field, token):
    source = _cell()
    source["inventory"][0]["unit"] = "umol"
    marker = b'"amount":1.0' if field == "amount" else b'"temperature_K":298.15'
    raw = core.encode(source).replace(marker, b'"' + field.encode() + b'":' + token)
    assert token in raw
    try:
        decision = core.decode(server.execute("world-check", raw))
    except ValueError:
        return  # Rejection during decoding is also valid.
    assert decision["status"] == "REFUSED"


def test_decimal_alias_cannot_change_externally_pinned_world():
    record = world.run(_cell())
    pin = record["verification"]["record_sha256"]
    raw = core.encode(record)
    marker = b'"amount":1.0'
    assert raw.count(marker) == 1
    assert server.execute("world-replay", raw, pin=pin) == raw
    # Equal decimal values with redundant zeros remain the same declaration.
    assert (
        server.execute("world-replay", raw.replace(marker, b'"amount":1.0000'), pin=pin)
        == raw
    )
    altered = raw.replace(marker, b'"amount":1.000000000000000001')
    with pytest.raises(ValueError):
        server.execute("world-replay", altered, pin=pin)


def test_rehashed_native_substitution_and_wrong_child_fault(monkeypatch):
    source = _cell()
    alternative = deepcopy(source)
    alternative["inventory"][0]["amount"] = 2.0
    child = world.run(alternative)["record"]
    record = world.run(source)
    record["record"] = child
    record["verification"]["native_record_sha256"] = child["verification"][
        "record_sha256"
    ]
    _rehash(record)
    with pytest.raises(ValueError):
        world.replay(record)
    # Simulate a dispatch error returning an internally valid sibling record.
    monkeypatch.setattr(world.instrument, "run", lambda native: deepcopy(child))
    with pytest.raises(ValueError):
        world.run(source)
