"""Optional, source-only enclosure of a replayed synthetic field's sampled amounts.

The bound is relative to the represented, unsplit finite-volume tracer model.
It does not bound continuum discretization, parameter validity, face integrals,
interpolation between samples or error relative to any physical system.
"""

import math
from dataclasses import dataclass
from fractions import Fraction as F
from pathlib import Path

from experiments.sandbox_foundation.affine_trajectory import (
    _check_contraction,
    _TaylorBudget,
    _up,
)
from experiments.sandbox_foundation.green_endpoint import Enclosure, _enclose

from . import core, field

_LIMIT = 1_500_000
_TERMS = 64
_SUBDIVISIONS = (1, 2, 4, 8, 16)
_RADIUS = F("1e-12")


def _source():
    return core._sha(core.encode([field._source_pin(), core._sha(Path(__file__).read_bytes())]))


_IMPORTED = _source()


def _generator(s, stage):
    """Read the admitted declarations directly, in A, B, S row-major blocks."""
    nx, count = s["nx"], s["nx"] * s["ny"]
    volume = F(s["cell_volume_L"])
    matrix = [[F(0)] * (3 * count + 1) for _ in range(3 * count + 1)]

    def move(i, j, rate):
        matrix[i][i] -= rate
        matrix[j][i] += rate

    closed = set(map(tuple, s["walls"])) | (set(map(tuple, s["valves"])) - set(map(tuple, stage["open"])))
    for i in range(count):
        matrix[i][-1] = F(s["inlet_mol_s"][i])
        matrix[i][i] -= F(s["outlet_L_s"][i]) / volume
        if i in s["reactive_cells"]:
            move(i, i + count, F(s["forward_s"]))
            move(i + count, i, F(s["reverse_s"]))
        move(i + 2 * count, i, F(s["dissolution_s"]))
        right = [i + 1] if (i + 1) % nx else []
        down = [i + nx] if i + nx < count else []
        for j in right + down:
            if (i, j) in closed:
                continue
            for offset, species in ((0, "A"), (count, "B")):
                rate = F(s["conductance_L_s"][species]) / volume
                move(i + offset, j + offset, rate)
                move(j + offset, i + offset, rate)
    _check_contraction(matrix, (1,) * (3 * count))
    return matrix


class _Exhausted(Exception):
    """Reference budget exhausted, so no bound is returned."""


@dataclass
class _Work:
    products: int = 0

    def spend(self, n):
        if self.products + n > _LIMIT:
            raise _Exhausted("sparse product budget")
        self.products += n


class _Action:
    """Compile one exact hG as an integer sparse matrix over a common denominator."""

    def __init__(self, matrix, dt, *, direct=False):
        self.matrix = matrix
        self.dt = dt
        sparse = [[(j, value * dt) for j, value in enumerate(row) if value] for row in matrix]
        self.nz = sum(map(len, sparse))
        d = math.lcm(*(v.denominator for row in sparse for _, v in row))
        self.direct = direct or d.bit_length() > 512
        if not self.direct:
            self.d = d
            self.rows = [[(j, v.numerator * (d // v.denominator)) for j, v in row] for row in sparse]
            self.norm = max(sum(abs(x) for _, x in row) for row in self.rows)

    def apply(self, start, atol, terms, work):
        if self.direct:
            # Constrain even the fallback before calling the reference.
            available = terms if not self.nz else min(terms, (_LIMIT - work.products) // self.nz)
            box = _enclose(self.matrix, start, _TaylorBudget(self.dt, atol, available))
            work.spend(self.nz * (box.degree + 1 if box else available))
            if box is None and available < terms:
                raise _Exhausted("sparse product budget")
            return box

        # Every start is a recentered binary64 vector. For y=(start,1),
        # term/den tracks (hG)^k y/k! and total/den the sum through k.
        ratios = [float(x).as_integer_ratio() for x in start] + [(1, 1)]
        den = max(b for _, b in ratios)
        term = total = [a * (den // b) for a, b in ratios]
        for degree in range(terms):
            work.spend(self.nz)
            term = [sum(a * term[j] for j, a in row) for row in self.rows]
            factor = self.d * (degree + 1)
            qden = self.d * (degree + 2)
            size = max(map(abs, term))
            if not size or self.norm < qden:
                # Test the geometric remainder by integer cross products.
                num = size * qden
                div = den * factor * (qden - self.norm) if size else 1
                if 8 * num * atol.denominator <= div * atol.numerator:
                    return Enclosure(tuple(F(x, den) for x in total[:-1]), F(num, div), degree)
            total = [x * factor + y for x, y in zip(total, term)]
            den *= factor
        return None


def _advance(actions, start, radius, gaps, work):
    n = len(start)
    for pieces in _SUBDIVISIONS:
        action = actions[pieces]
        center, error, degrees = start, radius, []
        for _ in range(pieces):
            box = action.apply(center, _RADIUS / (n * gaps * pieces), _TERMS, work)
            if box is None:
                break
            center = tuple(F(float(x)) for x in box.center_mol)
            rounding = sum(abs(a - b) for a, b in zip(center, box.center_mol, strict=True))
            error = _up(error + n * box.radius_mol + rounding)
            degrees.append(box.degree)
        else:
            if error > _RADIUS:
                raise _Exhausted("reference radius")
            return center, error, degrees
    raise _Exhausted("Taylor terms or subdivision budget")


def _upper(value):
    x = float(value)
    return math.nextafter(x, math.inf) if F(x) < value else x


def _amounts(data):
    return tuple(F(x) for name in ("A", "B", "S") for x in data[name])


def _bounds(s, record, *, direct=False):
    """Private numerical comparison for an already replayed record."""
    center, radius, work = _amounts(s["initial_mol"]), F(0), _Work()
    history, frames = record["result"]["frames"], []
    gaps = sum(stage["steps"] for stage in s["stages"])
    dt = F(s["dt_s"])
    step = 0
    try:
        for i, stage in enumerate(s["stages"]):
            matrix = _generator(s, stage)
            actions = {p: _Action(matrix, dt / p, direct=direct) for p in _SUBDIVISIONS}
            pin = core._sha(core.encode([record["verification"]["spec_sha256"], i, stage]))
            for j in range(stage["steps"] + 1):
                degrees = []
                if j:
                    center, radius, degrees = _advance(actions, center, radius, gaps, work)
                    step += 1
                row = history[len(frames)]
                side = "START" if j == 0 else "END" if j == stage["steps"] else "SAMPLE"
                if (row["index"], row["stage"], row["step"], row["side"]) != (len(frames), i, step, side):
                    raise ValueError("field chronology mismatch")
                values = _amounts(row["amounts_mol"])
                bound = max(abs(c - x) for c, x in zip(center, values, strict=True)) + radius
                frames.append({
                    "index": len(frames), "stage": i, "stage_sha256": pin, "step": step, "side": side,
                    "time_exact_s": str(step * dt), "clock_rounding_s": str(F(row["time_s"]) - step * dt),
                    "reference_radius_mol": str(radius), "degrees": degrees,
                    "state_error_upper_exact_mol": str(bound), "state_error_upper_mol": _upper(bound),
                })
    except _Exhausted as err:
        return {"status": "INCOMPLETE_REFERENCE", "reason": str(err), "frames": [],
                "products": work.products, "max_state_error_upper_mol": None}
    if len(frames) != len(history):
        raise ValueError("unexpected extra field sample")
    return {"status": "ENCLOSED", "frames": frames, "products": work.products,
            "max_state_error_upper_mol": max(f["state_error_upper_mol"] for f in frames)}


def certificate(spec, record):
    """Replay a caller-selected experiment, then enclose every reported inventory.

    ENCLOSED gives an absolute error upper bound, without a tolerance verdict.
    INCOMPLETE_REFERENCE carries no bound. Invalid inputs raise ValueError.
    """
    if _source() != _IMPORTED:
        raise ValueError("field certificate source changed since import")
    s = field.admit(spec)
    saved = field._snapshot(record)
    core._fields(saved, "spec result verification")
    if core.encode(saved["spec"]) != core.encode(s):
        raise ValueError("field specification differs from expected experiment")
    fresh = field.replay(saved)
    identity = fresh["verification"]
    result = {
        "schema": "vitriol-field-bound/1",
        "scope": "sampled A, B and S inventories, unsplit isothermal finite-volume tracer model",
        "parameter_basis": "exact represented binary64 inputs",
        "uncertainty": "UNKNOWN", "empirical": "UNVERIFIED",
        "source_sha256": _IMPORTED, "field_source_sha256": identity["source_sha256"],
        "spec_sha256": identity["spec_sha256"], "model_sha256": identity["model_sha256"],
        "record_sha256": identity["record_sha256"],
        "limits": {"terms": _TERMS, "parts": max(_SUBDIVISIONS), "products": _LIMIT,
                   "reference_radius_mol": str(_RADIUS)},
        **_bounds(s, fresh),
    }
    if _source() != _IMPORTED:
        raise ValueError("field certificate source changed during execution")
    result["certificate_sha256"] = core._sha(core.encode(result))
    return result


def _same(expected, supplied):
    if type(expected) is not type(supplied):
        return False
    if type(expected) is dict:
        return (len(supplied) == len(expected) and all(type(k) is str for k in supplied)
                and all(k in supplied and _same(v, supplied[k]) for k, v in expected.items()))
    if type(expected) is list:
        return len(expected) == len(supplied) and all(_same(x, y) for x, y in zip(expected, supplied))
    if type(expected) is float:
        return expected.hex() == supplied.hex()
    return expected == supplied


def verify_certificate(spec, record, receipt):
    """Regenerate from expected inputs. Matching an incomplete receipt grants no bound."""
    return _same(certificate(spec, record), receipt)
