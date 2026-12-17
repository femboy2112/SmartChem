"""Bounded finite-volume experiments over XXV. Neutral synthetic tracers only.

A and B are aqueous forms, S is an immobile solid. Each carries exactly
one bookkeeping unit X. Grains are a lossless projection of S inventory.
The affine comparison independently integrates this *discrete* model.
"""

from __future__ import annotations

import math
import platform
from dataclasses import replace
from fractions import Fraction
from pathlib import Path

import numpy as np
import scipy
from scipy.linalg import expm

import smartchem
from experiments.sandbox_foundation import reactive_grid_xxv as grid
from experiments.sandbox_foundation.general_kernel import Phase, Species
from experiments.sandbox_foundation.particles_xxv import GrainProjection
from experiments.vitriol import core

SCHEMA = "vitriol-field/1"
QUANTUM = Fraction(1, 1024)
SPECIES = ("A", "B", "S")
PHASES = (Phase.AQUEOUS, Phase.AQUEOUS, Phase.SOLID)


def _source_pin():
    kernel = core._source_pin()
    if kernel != core._IMPORTED_SOURCE:
        raise ValueError(
            "kernel source changed after import, restart the Python process"
        )
    return core._sha(
        core.encode(
            {
                "core_and_kernel": kernel,
                "field.py": core._sha(Path(__file__).read_bytes()),
            }
        )
    )


_IMPORTED_SOURCE = _source_pin()


def example() -> dict:
    """A sealed four-by-three network with one valve and two reactive cells."""
    return {
        "schema": SCHEMA,
        "model": "tracer",
        "nx": 4,
        "ny": 3,
        "cell_volume_L": 1,
        "temperature_K": 298.15,
        "dt_s": 0.5,
        "scheme": "strang",
        "initial_mol": {
            "A": [0.01] + [0] * 11,
            "B": [0] * 12,
            "S": [0] * 11 + [0.005],
        },
        "conductance_L_s": {"A": 0.25, "B": 0.05},
        "reactive_cells": [2, 6],
        "forward_s": 0.3,
        "reverse_s": 0.1,
        "dissolution_s": 0.2,
        "walls": [[1, 2], [9, 10]],
        "valves": [[5, 6]],
        "inlet_mol_s": [0] * 12,
        "outlet_L_s": [0] * 12,
        "stages": [{"steps": 4, "open": []}, {"steps": 8, "open": [[5, 6]]}],
    }


def _snapshot(obj):
    """Bound Python inputs before encoding, including deep and aliased trees."""
    nodes, characters = 100_000, core.LIMIT

    def check(x, depth=0):
        nonlocal nodes, characters
        nodes -= 1
        if depth > 16 or nodes < 0:
            raise ValueError("field input too large or deeply nested")
        if type(x) is dict:
            for k, v in x.items():
                if type(k) is not str:
                    raise ValueError("expected plain JSON object keys")
                check(k, depth + 1)
                check(v, depth + 1)
        elif type(x) is list:
            for v in x:
                check(v, depth + 1)
        elif type(x) is str:
            characters -= len(x)
            if characters < 0:
                raise ValueError("field input too large")
        elif (
            type(x) is int
            and x.bit_length() <= 64
            or type(x) is float
            and math.isfinite(x)
        ):
            return
        else:
            raise ValueError("expected plain field data and finite numbers")

    check(obj)
    return core.decode(core.encode(obj))


def _integer(x, low, high, name):
    if type(x) is not int or not low <= x <= high:
        raise ValueError(f"expected {name} integer in [{low}, {high}]")
    return x


def _value(x, high, unit):
    value = core._quantity(x, 0, high, unit)
    if 0 < value < 1e-8:
        raise ValueError(f"nonzero {unit} entries must be at least 1e-8")
    return value


def _array(values, size, name):
    if type(values) is not list or len(values) != size:
        raise ValueError(f"expected {size} {name} entries")
    return values


def _faces(pairs, nx, count):
    if type(pairs) is not list:
        raise ValueError("expected a list of oriented faces")
    seen = set()
    for pair in pairs:
        a, b = _array(pair, 2, "face endpoint")
        for cell in (a, b):
            _integer(cell, 0, count - 1, "cell")
        if not (b == a + nx or (b == a + 1 and b // nx == a // nx)):
            raise ValueError("faces must point right or down between adjacent cells")
        if (a, b) in seen:
            raise ValueError("duplicate face")
        seen.add((a, b))
    return seen


def admit(spec: dict) -> dict:
    """Check grammar and model domain. Integration may still refuse a solve."""
    s = _snapshot(spec)
    core._fields(s, " ".join(example()))
    if s["schema"] != SCHEMA or s["model"] != "tracer":
        raise ValueError("unsupported field schema or model")
    if s["scheme"] not in ("strang", "lie", "monolithic"):
        raise ValueError("unsupported scheme")
    nx = _integer(s["nx"], 1, 8, "nx")
    count = nx * _integer(s["ny"], 1, 8, "ny")
    if count > 36:
        raise ValueError("maximum 36 cells")
    core._quantity(s["cell_volume_L"], 0.1, 2, "L")
    core._quantity(s["dt_s"], 0.01, 2, "s")
    if s["temperature_K"] != 298.15:
        raise ValueError("only the isothermal 298.15 K model is available")
    core._fields(s["initial_mol"], "A B S")
    core._fields(s["conductance_L_s"], "A B")
    for stocks in s["initial_mol"].values():
        for x in _array(stocks, count, "inventory"):
            _value(x, 0.1, "mol")
    for x in s["conductance_L_s"].values():
        _value(x, 1, "L/s")
    for x in _array(s["inlet_mol_s"], count, "inlet"):
        _value(x, 0.001, "mol/s")
    for x in _array(s["outlet_L_s"], count, "outlet"):
        _value(x, 1, "L/s")
    for key in ("forward_s", "reverse_s", "dissolution_s"):
        _value(s[key], 1, "1/s")
    cells = s["reactive_cells"]
    if type(cells) is not list:
        raise ValueError("expected a list of reactive cells")
    for i in cells:
        _integer(i, 0, count - 1, "reactive cell")
    if len(set(cells)) != len(cells):
        raise ValueError("duplicate reactive cell")
    valves = _faces(s["valves"], nx, count)
    if valves & _faces(s["walls"], nx, count):
        raise ValueError("a wall cannot be a valve")
    if type(s["stages"]) is not list or not 1 <= len(s["stages"]) <= 4:
        raise ValueError("expected one to four stages")
    total = 0
    for stage in s["stages"]:
        core._fields(stage, "steps open")
        total += _integer(stage["steps"], 1, 24, "stage steps")
        if not _faces(stage["open"], nx, count) <= valves:
            raise ValueError("cannot open an undeclared valve")
    if total > 24:
        raise ValueError("maximum 24 total steps")
    return s


def _compile(s):
    nx = s["nx"]

    def cell(i):
        return (i % nx, i // nx)

    def valve(a, b):
        return f"v{a}_{b}"

    def boundary(key):
        return tuple((cell(i), "A", v) for i, v in enumerate(s[key]) if v)

    reactions = []
    if s["reactive_cells"] and (s["forward_s"] or s["reverse_s"]):
        reactions.append(
            grid.GridReaction(
                "convert",
                (("A", -1), ("B", 1)),
                s["forward_s"],
                s["reverse_s"],
                frozenset(map(cell, s["reactive_cells"])),
            )
        )
    if s["dissolution_s"]:
        reactions.append(
            grid.GridReaction(
                "release",
                (("S", -1), ("A", 1)),
                s["dissolution_s"],
                0,
            )
        )
    spec = grid.ReactiveGridSpec(
        nx,
        s["ny"],
        species=tuple(Species.of(n, {"X": 1}, 0, p) for n, p in zip(SPECIES, PHASES)),
        conductance=tuple(
            (n, grid.SyntheticConductance(s["conductance_L_s"].get(n, 0)))
            for n in SPECIES
        ),
        cell_volume_L=s["cell_volume_L"],
        T_K=s["temperature_K"],
        walls=frozenset((cell(a), cell(b)) for a, b in s["walls"]),
        valves=tuple((valve(a, b), cell(a), cell(b)) for a, b in s["valves"]),
        sources=boundary("inlet_mol_s"),
        sinks=boundary("outlet_L_s"),
        reactions=tuple(reactions),
    )
    segments = tuple(
        grid.ValveSegment(
            f"stage{i}",
            stage["steps"] * s["dt_s"],
            frozenset(valve(a, b) for a, b in stage["open"]),
        )
        for i, stage in enumerate(s["stages"])
    )
    initial = {
        c: {n: s["initial_mol"][n][i] for n in SPECIES}
        for i, c in enumerate(spec.cells())
    }
    return spec, initial, segments


def _frame(run, index, stage, step, side):
    frame = run.frames[step]
    if side == "START":
        segment = run.segments[stage]
        # The state is continuous. Re-evaluate the face observables after
        # the switch, even when the same instant was the prior stage's END.
        frame = replace(
            frame, segment=segment.name, open_valves=tuple(sorted(segment.open_valves))
        )
    rendered = grid.frame_dict(run, frame)
    fields = rendered["fields"]
    amounts = {n: fields[n]["amount_mol"] for n in SPECIES}
    grains = GrainProjection.of(rendered["cells"], amounts["S"], quantum=QUANTUM)

    def position(xy):
        return xy[0] + run.spec.nx * xy[1]

    return {
        "index": index,
        "stage": stage,
        "step": step,
        "time_s": frame.time_s,
        "side": side,
        "snapshot": rendered["snapshot"],
        "amounts_mol": amounts,
        "concentrations_mol_L": {
            n: fields[n]["concentration_mol_per_L"] for n in ("A", "B")
        },
        "grains": list(grains.grains),
        "residual_mol": [str(r) for r in grains.residual],
        "totals_mol": dict(frame.total_mol),
        "faces": [
            {
                "tail": position(face["tail"]),
                "head": position(face["head"]),
                "state": face["state"],
                "flux_mol_s": face["face_flux_mol_per_s"],
            }
            for face in rendered["faces"]
        ],
    }


def _reference_balance(s, faces, change, integral, duration):
    """Integrate signed rates from ∫n dt for the unsplit affine reference.

    An endpoint inventory change cannot determine circulation around a cycle.
    Each edge integral comes from the constitutive law, then the incidence
    sum is tested independently against the reference endpoint changes.
    """
    volume = s["cell_volume_L"]
    a, b, solid = integral
    inlet = np.asarray(s["inlet_mol_s"]) * duration
    outlet = -np.asarray(s["outlet_L_s"], dtype=float) * a / volume
    release = solid * s["dissolution_s"]
    convert = np.zeros_like(a)
    for cell in s["reactive_cells"]:
        convert[cell] = s["forward_s"] * a[cell] - s["reverse_s"] * b[cell]
    net = np.array([inlet + outlet + release - convert, convert, -release])
    edges = []
    for face in faces:
        tail, head = face["tail"], face["head"]
        transfer = np.zeros(3)
        if face["state"] in ("OPEN", "VALVE_OPEN"):
            for j, name in enumerate(("A", "B")):
                k = s["conductance_L_s"][name]
                transfer[j] = k * (integral[j, tail] - integral[j, head]) / volume
        net[:, tail] -= transfer
        net[:, head] += transfer
        edges.append(
            {
                "tail": tail,
                "head": head,
                "transfer_mol": dict(zip(SPECIES, transfer.tolist())),
            }
        )
    residual = float(np.max(np.abs(change - net)))
    if not residual <= 1e-11:
        raise ValueError("affine reference failed its cell balance check")
    return {
        "faces": edges,
        "inlet_A_mol": inlet.tolist(),
        "outlet_A_mol": outlet.tolist(),
        "A_to_B_mol": convert.tolist(),
        "S_to_A_mol": release.tolist(),
        "change_mol": dict(zip(SPECIES, change.tolist())),
        "max_cell_species_residual_mol": residual,
    }


def _reference_stage(s, spec, segment, start, frames):
    """One autonomous stage with piecewise constant topology.

    For n' = (T+R)n + q, augment with a constant 1 and I' = n.
    I starts at zero each stage. The n channel continues from the previous
    reference endpoint, never from the approximate split trajectory.
    """
    t, r, q, order = grid.reference_generator(spec, segment.open_valves)
    # XXV assembles its own geometry in column-major order.
    perm = [order[n, c] for n in SPECIES for c in spec.cells()]
    m = q.size
    generator = np.zeros((2 * m + 1, 2 * m + 1))
    generator[:m, :m] = (t + r)[np.ix_(perm, perm)]
    generator[:m, m] = q[perm]
    generator[m + 1 :, :m] = np.eye(m)
    stepper = expm(s["dt_s"] * generator)
    state = np.concatenate((start.ravel(), [1.0], np.zeros(m)))
    for j, frame in enumerate(frames):
        if j:
            state = stepper @ state
        estimate = state[:m].reshape(start.shape)
        observed = np.array([frame["amounts_mol"][n] for n in SPECIES])
        frame["state_error_estimate_mol"] = float(np.max(np.abs(estimate - observed)))
    integral = state[m + 1 :].reshape(start.shape)
    balance = _reference_balance(
        s, frames[0]["faces"], estimate - start, integral, segment.duration_s
    )
    return estimate, balance


def _result(s, run):
    frames, ledgers = [], []
    reference = np.array([s["initial_mol"][n] for n in SPECIES], dtype=float)
    step = 0
    for i, (segment, led) in enumerate(zip(run.segments, run.ledgers)):
        first = len(frames)
        for j in range(led.n_steps + 1):
            side = "START" if j == 0 else ("END" if j == led.n_steps else "SAMPLE")
            frames.append(_frame(run, len(frames), i, step + j, side))
        step += led.n_steps
        reference, balance = _reference_stage(
            s, run.spec, segment, reference, frames[first:]
        )
        change, external = led.material["X"]
        ledgers.append(
            {
                "stage": i,
                "start_state_sha256": run.segment_start_digests[i],
                "component": "X",
                "change_mol": change,
                "external_mol": external,
                "residual_mol": change - external,
                "max_step_residual_mol": float(led.component_max_residual["X"]),
                "tolerance_mol": float(led.component_tolerance["X"]),
                "resolution": led.component_resolution["X"],
                "structural_tier": led.structural_tier,
                "positivity": led.positivity_verdict,
                "negative_minima_mol": dict(led.negative_minima),
                "reference_integrals": balance,
                "commutator_norm": grid.splitting_commutator_norm(
                    run.spec, segment.open_valves
                ),
            }
        )
    return {
        "model_domain": run.spec.model_domain,
        "phases": {n: p.value for n, p in zip(SPECIES, PHASES)},
        "quantum_mol": float(QUANTUM),
        "frames": frames,
        "ledgers": ledgers,
        "max_residual_mol": max(x["max_step_residual_mol"] for x in ledgers),
        "state_error_estimate_mol": max(f["state_error_estimate_mol"] for f in frames),
    }


def run(spec: dict) -> dict:
    """Compute all declared macro samples and both sides of topology events."""
    s = admit(spec)
    source = _source_pin()
    if source != _IMPORTED_SOURCE:
        raise ValueError("source changed after import, restart the Python process")
    trajectory = grid.run_reactive_grid(*_compile(s), dt=s["dt_s"], scheme=s["scheme"])
    result = _result(s, trajectory)
    verification = {
        "schema": "vitriol-field-receipt/1",
        "spec_sha256": core._sha(core.encode(s)),
        "source_sha256": source,
        "runtime": {
            "python": platform.python_version(),
            "numpy": np.__version__,
            "scipy": scipy.__version__,
            "smartchem": smartchem.__version__,
        },
        "model_sha256": grid.model_identity(trajectory),
        "kernel": grid.run_numerics(trajectory),
        "disposition": "MODELED",
        "parameters": "SYNTHETIC",
        "uncertainty": "UNKNOWN",
        "empirical": "UNVERIFIED",
        "observation": "all macro steps and both sides of each switch",
        "material": "one neutral formal unit X per A, B and S",
        "solid": "immobile S with illustrative first-order release to A",
        "conversion": "first-order reversible A to B only in selected cells",
        "boundary": "constant inlet and first-order outlet of A, otherwise sealed",
        "concentration": "well-mixed cell aqueous mol/L, ideal solution",
        "splitting": "Frobenius commutator norm of affine generators in mol and s",
        "flux": "instantaneous, positive tail to head, mol/s",
        "reference_integrals": (
            "Unsplit affine reference per stage, signed mol. Positive face transfer "
            "points tail to head. Boundary terms are positive into the cell."
        ),
        "state_error_method": (
            "Sampled max absolute difference to a matrix exponential with the "
            "independently assembled XXV generator. Estimate only. Spatial "
            "truncation and error between observations are unbounded."
        ),
    }
    if source != _source_pin():
        raise ValueError("source changed during execution")
    record = {"spec": s, "result": result, "verification": verification}
    verification["record_sha256"] = core._sha(core.encode(record))
    return _snapshot(record)


def replay(record: dict, *, expected_sha256: str | None = None) -> dict:
    """Recompute every field. Only an independent pin binds experiment choice."""
    saved = _snapshot(record)
    core._fields(saved, "spec result verification")
    fresh = run(saved["spec"])
    if expected_sha256 is not None and (
        type(expected_sha256) is not str
        or fresh["verification"]["record_sha256"] != expected_sha256
    ):
        raise ValueError("external record pin mismatch")
    if core.encode(saved) != core.encode(fresh):
        raise ValueError("replay mismatch in specification, source, runtime or output")
    return fresh
