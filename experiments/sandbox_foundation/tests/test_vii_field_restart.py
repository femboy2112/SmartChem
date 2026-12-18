"""Specification-first whole-stage restart tests over the public tracer contract."""
from __future__ import annotations

from experiments.vitriol import core, field, field_restart as restart


def scene(scheme="strang"):
    return {
        "schema": "vitriol-field/1",
        "model": "tracer",
        "nx": 2,
        "ny": 1,
        "cell_volume_L": 0.75,
        "temperature_K": 298.15,
        "dt_s": 0.1,
        "scheme": scheme,
        "initial_mol": {"A": [0.003, 0.0], "B": [0.0, 0.002], "S": [0.0031, 0.0]},
        "conductance_L_s": {"A": 0.08, "B": 0.05},
        "reactive_cells": [1],
        "forward_s": 0.1,
        "reverse_s": 0.07,
        "dissolution_s": 0.04,
        "walls": [],
        "valves": [[0, 1]],
        "inlet_mol_s": [0.0001, 0],
        "outlet_L_s": [0, 0.03],
        "stages": [
            {"steps": 2, "open": []},
            {"steps": 3, "open": [[0, 1]]},
            {"steps": 1, "open": []},
        ],
    }


def test_first_cut_and_native_canonical_equivalence():
    spec = scene()
    partial = restart.advance(spec)
    assert partial.status == "PAUSED" and partial.completed == 1
    assert partial.record is None
    done = restart.advance(spec, checkpoint=partial.checkpoint, expected_sha256=partial.sha256, stages=2)
    assert done.status == "COMPLETE" and done.completed == 3
    assert core.encode(done.record) == core.encode(field.run(spec))
