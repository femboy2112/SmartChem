"""Synthetic constant-capacity heat diffusion in isolation from chemistry.

Each cell has U = C T, each active internal face conducts G(T_tail−T_head)
and an exterior reservoir adds G_b(T_b−T). No reaction, fluid motion,
temperature-dependent parameter, phase transition or equipment control.
"""

from __future__ import annotations

import math
import platform
from pathlib import Path

import numpy as np
import scipy
from scipy.linalg import expm
from scipy.special import exprel

from experiments.sandbox_foundation import reactive_grid_xxv as grid
from experiments.sandbox_foundation import twocell

from . import core, field

SCHEMA = "vitriol-thermal/1"
CENTER_K = 298.15
TEMP_TOL_K = 1e-10
CELL_TOL_J = 1e-9
TOTAL_TOL_J = 1e-8


def _source():
    parent = field._source_pin()
    if parent != field._IMPORTED_SOURCE:
        raise ValueError("field source changed after import")
    return core._sha(
        core.encode(
            {"field": parent, "thermal.py": core._sha(Path(__file__).read_bytes())}
        )
    )


_IMPORTED = _source()


def example() -> dict:
    """Two stages of synthetic conduction, one wall and one switched valve."""
    return {
        "schema": SCHEMA,
        "nx": 3,
        "ny": 2,
        "capacity_J_K": 3,
        "conductance_W_K": 0.4,
        "initial_K": [307.15, 297.15, 282.15, 288.15, 300.15, 303.15],
        "walls": [[0, 1]],
        "valves": [[1, 4]],
        "dt_s": 0.25,
        "stages": [
            {
                "steps": 4,
                "open": [],
                "baths": [
                    {
                        "cell": 2,
                        "side": "E",
                        "temperature_K": 312.15,
                        "conductance_W_K": 0.6,
                    }
                ],
            },
            {
                "steps": 4,
                "open": [[1, 4]],
                "baths": [
                    {
                        "cell": 3,
                        "side": "W",
                        "temperature_K": 280.15,
                        "conductance_W_K": 0.5,
                    }
                ],
            },
        ],
    }


def _temperature(x):
    return core._quantity(x, 278.15, 318.15, "K")


def _conductance(x):
    return core._quantity(x, 0.01, 1, "W/K")


def _contacts(stage, nx, ny):
    baths = stage["baths"]
    if type(baths) is not list or len(baths) > 2 * (nx + ny):
        raise ValueError("expected contacts on exterior faces only")
    contacts = {}
    for bath in baths:
        core._fields(bath, "cell side temperature_K conductance_W_K")
        cell = field._integer(bath["cell"], 0, nx * ny - 1, "cell")
        side = bath["side"]
        y, x = divmod(cell, nx)
        distances = {"N": y, "S": ny - 1 - y, "E": nx - 1 - x, "W": x}
        if type(side) is not str or distances.get(side) != 0:
            raise ValueError("reservoir contact must lie on an exterior face")
        if (cell, side) in contacts:
            raise ValueError("duplicate exterior thermal contact")
        contacts[cell, side] = twocell.ThermalBoundary(
            "reservoir",
            T_res_K=_temperature(bath["temperature_K"]),
            G_res_W_per_K=_conductance(bath["conductance_W_K"]),
        )
    return contacts


def admit(spec: dict) -> dict:
    """Validate and detach the complete closed thermal wire."""
    s = field._snapshot(spec)
    core._fields(s, " ".join(example()))
    if s["schema"] != SCHEMA:
        raise ValueError("unsupported thermal schema")
    nx = field._integer(s["nx"], 1, 8, "nx")
    ny = field._integer(s["ny"], 1, 8, "ny")
    n = nx * ny
    if n > 36:
        raise ValueError("maximum 36 thermal cells")
    core._quantity(s["dt_s"], 0.01, 2, "s")
    core._quantity(s["capacity_J_K"], 1, 100, "J/K")
    _conductance(s["conductance_W_K"])
    for t in field._array(s["initial_K"], n, "temperature"):
        _temperature(t)
    valves = field._faces(s["valves"], nx, n)
    if valves & field._faces(s["walls"], nx, n):
        raise ValueError("a wall cannot be a valve")
    if type(s["stages"]) is not list or not 1 <= len(s["stages"]) <= 4:
        raise ValueError("expected one to four stages")
    total = 0
    for stage in s["stages"]:
        core._fields(stage, "steps open baths")
        total += field._integer(stage["steps"], 1, 24, "steps")
        if not field._faces(stage["open"], nx, n) <= valves:
            raise ValueError("cannot open an undeclared valve")
        _contacts(stage, nx, ny)
    if total > 24:
        raise ValueError("maximum 24 steps")
    return s


def _operator(s, stage):
    """Build a symmetric generator for θ = T − CENTER_K in common-C cells."""
    nx, ny = s["nx"], s["ny"]
    n = nx * ny
    walls = set(map(tuple, s["walls"]))
    valves = set(map(tuple, s["valves"]))
    opened = set(map(tuple, stage["open"]))
    faces = {}
    for face in grid.reference_open_faces(nx, ny, (), ()):
        key = tuple(sorted(y * nx + x for x, y in face))
        if key in walls:
            label = "WALL"
        elif key in valves:
            label = "VALVE_OPEN" if key in opened else "VALVE_CLOSED"
        else:
            label = "OPEN"
        faces[key] = label

    # For each open edge with incidence vector v, the contribution to
    # C θ' is −G vvᵀ θ. Its two oriented coefficients sum to zero.
    matrix = np.zeros((n, n))
    source = np.zeros(n)
    contacts = _contacts(stage, nx, ny)
    conductance = s["conductance_W_K"]
    faces = dict(sorted(faces.items()))
    for (i, j), label in faces.items():
        if label in ("OPEN", "VALVE_OPEN"):
            matrix[i, i] -= conductance
            matrix[j, j] -= conductance
            matrix[i, j] += conductance
            matrix[j, i] += conductance
    for (i, _), contact in contacts.items():
        matrix[i, i] -= contact.G_res_W_per_K
        source[i] += contact.G_res_W_per_K * (contact.T_res_K - CENTER_K)
    return matrix / s["capacity_J_K"], source / s["capacity_J_K"], faces, contacts


def _stepper(matrix, source, dt):
    # Evolve (θ, 1, I), where I' = θ. Reset I each sample interval.
    n = len(source)
    augmented = np.zeros((2 * n + 1, 2 * n + 1))
    augmented[:n, :n] = matrix
    augmented[:n, n] = source
    augmented[n + 1 :, :n] = np.eye(n)
    return expm(dt * augmented)[:, : n + 1]


def _balance(s, faces, contacts, previous, current, integral, dt):
    """Signed heat integrals, independently checked against C ΔT."""
    net = np.zeros(len(current))
    internals, boundaries = [], []
    for (i, j), label in faces.items():
        power = heat = 0.0
        if label in ("OPEN", "VALVE_OPEN"):
            g = s["conductance_W_K"]
            power = twocell.diffusive_inflow(g, current[j], current[i], 1)
            heat = g * (integral[i] - integral[j])
        net[i] -= heat
        net[j] += heat
        internals.append(
            {
                "tail": i,
                "head": j,
                "state": label,
                "power_W": float(power),
                "transfer_J": float(heat),
            }
        )
    for (i, side), b in contacts.items():
        ambient = b.T_res_K - CENTER_K
        heat = b.G_res_W_per_K * (dt * ambient - integral[i])
        net[i] += heat
        boundaries.append(
            {
                "cell": i,
                "side": side,
                "power_W": float(b.G_res_W_per_K * (ambient - current[i])),
                "transfer_J": float(heat),
                "reservoir_change_J": float(-heat),
            }
        )
    change = s["capacity_J_K"] * (current - previous)
    error = float(np.max(np.abs(change - net)))
    if not error <= CELL_TOL_J:
        raise ValueError("thermal cell energy balance failed")
    return {
        "faces": internals,
        "baths": boundaries,
        "change_J": change.tolist(),
        "external_J": math.fsum(b["transfer_J"] for b in boundaries),
        "max_cell_residual_J": error,
    }


def _integrate(s):
    dt = float(s["dt_s"])
    state = np.array(s["initial_K"], dtype=float) - CENTER_K
    reference = state.copy()
    step = 0
    frames, ledgers = [], []
    for index, stage in enumerate(s["stages"]):
        matrix, source, faces, contacts = _operator(s, stage)
        action = _stepper(matrix, source, dt)
        rates, basis = np.linalg.eigh(matrix)
        modal = basis.T @ reference
        forcing = basis.T @ source
        start = state.copy()
        targets = [b.T_res_K - CENTER_K for b in contacts.values()]
        low = min([float(min(start)), *targets])
        high = max([float(max(start)), *targets])
        external = []
        for j in range(stage["steps"] + 1):
            previous = state
            interval = dt if j else 0.0
            integral = np.zeros_like(state)
            if j:
                advanced = action @ np.append(state, 1.0)
                state = advanced[: len(source)]
                integral = advanced[len(source) + 1 :]
                step += 1
                # Modal reference evaluated from its own stage start. exprel
                # handles the removable singularity of (exp(x)−1)/x at zero.
                elapsed = j * dt
                x = rates * elapsed
                reference = basis @ (np.exp(x) * modal + elapsed * exprel(x) * forcing)
            error = float(np.max(np.abs(state - reference)))
            if not error <= TEMP_TOL_K:
                raise ValueError("spectral thermal reference disagrees")
            if min(state) < low - TEMP_TOL_K or max(state) > high + TEMP_TOL_K:
                raise ValueError("thermal maximum principle failed")
            balance = _balance(s, faces, contacts, previous, state, integral, interval)
            external.append(balance["external_J"])
            temperature = state + CENTER_K
            frames.append(
                {
                    "index": len(frames),
                    "stage": index,
                    "step": step,
                    "time_s": step * dt,
                    "interval_s": interval,
                    "side": "START"
                    if not j
                    else ("END" if j == stage["steps"] else "SAMPLE"),
                    "temperature_K": temperature.tolist(),
                    "energy_J": (s["capacity_J_K"] * temperature).tolist(),
                    "state_error_estimate_K": error,
                    **balance,
                }
            )
        change = math.fsum((state - start) * s["capacity_J_K"])
        total = math.fsum(external)
        if not abs(change - total) <= TOTAL_TOL_J:
            raise ValueError("thermal stage energy balance failed")
        ledgers.append(
            {
                "stage": index,
                "operator_sha256": core._sha(
                    core.encode(
                        {
                            "matrix_per_s": matrix.tolist(),
                            "source_K_per_s": source.tolist(),
                            "center_K": CENTER_K,
                        }
                    )
                ),
                "change_J": change,
                "external_J": total,
                "residual_J": change - total,
                "tolerance_J": TOTAL_TOL_J,
            }
        )
    return {
        "frames": frames,
        "ledgers": ledgers,
        "max_stage_residual_J": max(abs(x["residual_J"]) for x in ledgers),
        "max_cell_residual_J": max(f["max_cell_residual_J"] for f in frames),
        "state_error_estimate_K": max(f["state_error_estimate_K"] for f in frames),
    }


def run(spec: dict) -> dict:
    """Solve the synthetic heat network, keeping both sides of every event."""
    s = admit(spec)
    source = _source()
    if source != _IMPORTED:
        raise ValueError("thermal source changed after import")
    result = _integrate(s)
    if source != _source():
        raise ValueError("thermal source changed during execution")
    checks = {
        "schema": "vitriol-thermal-receipt/1",
        "source_sha256": source,
        "spec_sha256": core._sha(core.encode(s)),
        "model_sha256": core._sha(
            core.encode(
                {
                    "spec": s,
                    "operators": [x["operator_sha256"] for x in result["ledgers"]],
                }
            )
        ),
        "runtime": {
            "python": platform.python_version(),
            "numpy": np.__version__,
            "scipy": scipy.__version__,
        },
        "units": {
            k: twocell.UNITS[k]
            for k in ("temperature", "time", "energy", "power", "heat_capacity")
        }
        | {"conductance": "W/K"},
        "disposition": "MODELED",
        "parameters": "SYNTHETIC",
        "empirical": "UNVERIFIED",
        "uncertainty": "UNKNOWN",
        "scope": "Standalone heat transfer. Constant capacity, no chemical coupling or reactive heating.",
        "ledger": "U = C T. Positive internal transfer goes tail to head, bath transfer enters cell. Signed J over preceding interval, instantaneous W at sample.",
        "solver": "Centered affine exponential with temperature integrals",
        "state_error_method": "Max sampled difference to spectral propagation of the same operator. No spatial or continuous-time error bound.",
        "temperature_tolerance_K": TEMP_TOL_K,
        "cell_tolerance_J": CELL_TOL_J,
    }
    record = {"spec": s, "result": result, "verification": checks}
    checks["record_sha256"] = core._sha(core.encode(record))
    return field._snapshot(record)


def replay(record: dict, *, expected_sha256: str | None = None) -> dict:
    """Recompute the entire record and compare an independent pin if supplied."""
    saved = field._snapshot(record)
    core._fields(saved, "spec result verification")
    fresh = run(saved["spec"])
    if expected_sha256 is not None and (
        type(expected_sha256) is not str
        or fresh["verification"]["record_sha256"] != expected_sha256
    ):
        raise ValueError("external record pin mismatch")
    if core.encode(saved) != core.encode(fresh):
        raise ValueError("thermal record differs from recomputation")
    return fresh
