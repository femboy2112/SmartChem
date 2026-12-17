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
