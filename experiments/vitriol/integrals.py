"""Channel enclosures for the unsplit finite-volume tracer equations.

Each interval describes the specified model. It is neither an observation
of a hidden solver accumulator nor an uncertainty interval for a material.
See docs/research/vitriol/integrals for the norm and tail argument.
"""

from fractions import Fraction as F
from pathlib import Path

from experiments.sandbox_foundation.affine_trajectory import _up

from . import core, field
from . import field_bound as fb


def _source():
    return core._sha(core.encode([fb._source(), core._sha(Path(__file__).read_bytes())]))


_IMPORTED = _source()


def _augmented(s, stage):
    """x'=A x+b, J'=x, with J reset to zero at each reference substep."""
    base = fb._generator(s, stage)
    n = len(base) - 1
    zero = [F(0)] * n
    rows = [row[:-1] + zero + [row[-1]] for row in base[:-1]]
    for i in range(n):
        row = [F(0)] * (2 * n + 1)
        row[i] = F(1)
        rows.append(row)
    return rows + [[F(0)] * (2 * n + 1)]


def _advance(actions, start, radius, gaps, work):
    n = len(start)
    for parts, action in actions.items():
        center, error, degrees = start, radius, []
        total, uncertainty = [F(0)] * n, F(0)
        for _ in range(parts):
            box = action.apply(center + (F(0),) * n, fb._RADIUS / (n * gaps * parts), fb._TERMS, work)
            if box is None:
                break
            # The stochastic contraction is only on x. For the primitive
            # add h times the *incoming* state radius, not a contraction
            # of the full augmented system.
            local = n * box.radius_mol
            uncertainty = _up(uncertainty + action.dt * error + local)
            for i, x in enumerate(box.center_mol[n:]):
                total[i] += x
            state = box.center_mol[:n]
            center = tuple(F(float(x)) for x in state)
            error = _up(error + local + sum(abs(a - b) for a, b in zip(state, center, strict=True)))
            degrees.append(box.degree)
        else:
            if error > fb._RADIUS or uncertainty > (1 + action.dt * parts) * fb._RADIUS:
                raise fb._Exhausted("state or integral radius")
            return center, error, total, uncertainty, degrees
    raise fb._Exhausted("Taylor terms or subdivision budget")


def _interval(center, radius):
    """Outward binary64 endpoints including for a negative center."""
    a, b = center - radius, center + radius
    return [-fb._upper(-a) if a else 0., fb._upper(b) if b else 0.]


def _direction(rate, primitive, error):
    # Nonnegative sources and a Metzler generator preserve the positive cone.
    lo, hi = _interval(rate * primitive, abs(rate) * error)
    lo, hi = (max(lo, 0.), hi) if rate >= 0 else (lo, min(hi, 0.))
    if lo > hi:
        raise ValueError("inconsistent directional interval")
    return [lo, hi]


def _edges(s, stage):
    nx = s["nx"]
    count = nx * s["ny"]
    walls = set(map(tuple, s["walls"]))
    valves = set(map(tuple, s["valves"]))
    opened = set(map(tuple, stage["open"]))
    for a in range(count):
        for b in (a + 1 if a % nx < nx - 1 else count, a + nx):
            if b < count:
                edge = (a, b)
                yield a, b, ("WALL" if edge in walls else "OPEN" if edge not in valves
                             else "VALVE_OPEN" if edge in opened else "VALVE_CLOSED")


def _channels(s, stage, primitive, error):
    volume = F(s["cell_volume_L"])
    count = s["nx"] * s["ny"]
    faces = []
    for a, b, state in _edges(s, stage):
        row = {"tail": a, "head": b, "state": state}
        for name, offset in (("A", 0), ("B", count)):
            k = F(s["conductance_L_s"][name]) / volume if state in ("OPEN", "VALVE_OPEN") else F(0)
            # The error is joint l1. |e_a-e_b| <= ||e||_1.
            row[name] = _interval(k * (primitive[a + offset] - primitive[b + offset]), k * error)
        faces.append(row)
    cells = []
    for i in range(count):
        active = i in s["reactive_cells"]
        kf = F(s["forward_s"]) if active else F(0)
        kr = F(s["reverse_s"]) if active else F(0)
        kd = F(s["dissolution_s"])
        kout = F(s["outlet_L_s"][i]) / volume
        cells.append({
            "cell": i,
            "A_to_B": _direction(kf, primitive[i], error),
            "B_to_A": _direction(kr, primitive[i + count], error),
            "S_to_A": _direction(kd, primitive[i + 2 * count], error),
            "in_A": _interval(F(s["dt_s"]) * F(s["inlet_mol_s"][i]), F(0)),
            "out_A": _direction(-kout, primitive[i], error),
        })
    return faces, cells


def _audit(before, after, radius, faces, cells):
    """Local conservation compatibility, with exact sums of emitted intervals."""
    lower, upper = [F(0)] * len(before), [F(0)] * len(before)

    def add(i, pair, sign=1):
        lo, hi = map(F, pair)
        if lo > hi:
            raise ValueError("reversed channel interval")
        lower[i] += lo if sign > 0 else -hi
        upper[i] += hi if sign > 0 else -lo

    n = len(cells)
    for row in faces:
        for key, offset in (("A", 0), ("B", n)):
            add(row["tail"] + offset, row[key], -1)
            add(row["head"] + offset, row[key])
    for i, row in enumerate(cells):
        for key in ("in_A", "out_A", "S_to_A", "B_to_A"):
            add(i, row[key])
        add(i, row["A_to_B"], -1)
        add(i+n, row["A_to_B"])
        add(i+n, row["B_to_A"], -1)
        add(i+2*n, row["S_to_A"], -1)
    for old, new, lo, hi in zip(before, after, lower, upper, strict=True):
        if not lo - radius <= new - old <= hi + radius:
            raise ValueError("incompatible local channel balance")


def _solve(s, *, direct=False):
    center = fb._amounts(s["initial_mol"])
    radius = F(0)
    dt = F(s["dt_s"])
    gaps = sum(stage["steps"] for stage in s["stages"])
    rows, work = [], fb._Work()
    try:
        for index, stage in enumerate(s["stages"]):
            matrix = _augmented(s, stage)
            actions = {p: fb._Action(matrix, dt / p, direct=direct) for p in fb._SUBDIVISIONS}
            for _ in range(stage["steps"]):
                old, incoming = center, radius
                center, radius, integral, error, degrees = _advance(actions, old, incoming, gaps, work)
                faces, cells = _channels(s, stage, integral, error)
                _audit(old, center, incoming + radius, faces, cells)
                rows.append({
                    "stage": index, "step": len(rows) + 1,
                    "from_exact_s": str(dt * len(rows)), "to_exact_s": str(dt * (len(rows)+1)),
                    "faces_mol": faces, "cells_mol": cells, "degrees": degrees,
                    "state_radius_mol": fb._upper(radius),
                    "primitive_radius_mol_s": fb._upper(error),
                })
    except fb._Exhausted as err:
        return {"status": "INCOMPLETE_REFERENCE", "reason": str(err), "steps": [], "products": work.products}
    return {"status": "ENCLOSED", "steps": rows, "products": work.products}


def certificate(spec, record, *, expected_sha256=None):
    """Check the native record and independently integrate its unsplit model."""
    if _source() != _IMPORTED:
        raise ValueError("integral source changed after import")
    s = field.admit(spec)
    saved = field._snapshot(record)
    core._fields(saved, "spec result verification")
    if core.encode(saved["spec"]) != core.encode(s):
        raise ValueError("unexpected tracer experiment")
    frozen = core.encode(saved)
    fresh = field.replay(saved, expected_sha256=expected_sha256)
    if core.encode(fresh) != frozen:
        raise ValueError("different replay result")
    pins = fresh["verification"]
    result = {
        "schema": "vitriol-field-integrals/1",
        "spec_sha256": pins["spec_sha256"], "record_sha256": pins["record_sha256"],
        "field_source_sha256": pins["source_sha256"], "model_sha256": pins["model_sha256"],
        "source_sha256": _IMPORTED,
        "scope": "unsplit synthetic tracer equations at represented inputs, independent of native splitting",
        "channels": "closed [lower, upper] in mol, positive tail to head, exits negative, reactions as named",
        "uncertainty": "UNKNOWN", "empirical": "UNVERIFIED",
        "limits": {"products": fb._LIMIT, "terms": fb._TERMS, "parts": max(fb._SUBDIVISIONS),
                   "reference_radius_mol": str(fb._RADIUS)},
        **_solve(s),
    }
    if _source() != _IMPORTED:
        raise ValueError("integral source changed during execution")
    result["certificate_sha256"] = core._sha(core.encode(result))
    return field._snapshot(result)


def verify(spec, record, receipt, *, expected_sha256=None):
    """Matching an incomplete result does not establish any bound."""
    expected = certificate(spec, record, expected_sha256=expected_sha256)
    try:
        return core.encode(expected) == core.encode(field._snapshot(receipt))
    except ValueError:
        return False


def main():
    import argparse
    import sys

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("path", help="native tracer record or - for stdin")
    parser.add_argument("--pin", help="externally retained native record SHA-256")
    args = parser.parse_args()
    try:
        if args.path == "-":
            raw = sys.stdin.buffer.read(core.LIMIT + 1)
        else:
            with open(args.path, "rb") as stream:
                raw = stream.read(core.LIMIT + 1)
        record = core.decode(raw)
        core._fields(record, "spec result verification")
        result = certificate(record["spec"], record, expected_sha256=args.pin)
        sys.stdout.buffer.write(core.encode(result) + b"\n")
    except (ValueError, OSError, RuntimeError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
