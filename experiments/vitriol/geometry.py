"""Uniform square-cell geometry for admitted VITRIOL fields.

The declarative wire specifies a cell edge, thickness and two positive
diffusivities. The field dispatcher still owns all transport and local laws.
Dimensions refer to the shortest round-trip decimal of each wire number.
"""

from __future__ import annotations

import math
from fractions import Fraction
from pathlib import Path

from . import core, field, instrument

SCHEMA = "vitriol-geometry/1"


def _source():
    child = instrument._source()
    if child != instrument._IMPORTED:
        raise ValueError("instrument source changed after import")
    return core._sha(
        core.encode(
            {"instrument": child, "geometry.py": core._sha(Path(__file__).read_bytes())}
        )
    )


_IMPORTED = _source()


def example() -> dict:
    """The tracer demonstration on 0.1 m square cells of depth 0.1 m."""
    s = field.example()
    del s["cell_volume_L"], s["conductance_L_s"]
    return {
        "schema": SCHEMA,
        "edge_m": 0.1,
        "thickness_m": 0.1,
        "diffusivity_m2_s": {"A": 0.0025, "B": 0.0005},
        "field": s,
    }


def _positive(x, quantity):
    if type(x) not in (float, int) or not math.isfinite(x) or x <= 0:
        raise ValueError(f"expected positive finite {quantity}")
    return Fraction(str(x))


def _binary(value):
    try:
        result = float(value)
    except OverflowError as exc:
        raise ValueError("geometry exceeds binary64 range") from exc
    if not math.isfinite(result) or result <= 0:
        raise ValueError("geometry outside positive binary64 range")
    return result


def _prepare(spec):
    s = field._snapshot(spec)
    core._fields(s, "schema edge_m thickness_m diffusivity_m2_s field")
    if s["schema"] != SCHEMA:
        raise ValueError("unsupported geometry schema")
    draft = s["field"]
    if type(draft) is not dict or draft.get("schema") != field.SCHEMA:
        raise ValueError("expected a field draft")
    if "cell_volume_L" in draft or "conductance_L_s" in draft:
        raise ValueError("geometry alone determines volume and conductances")
    core._fields(s["diffusivity_m2_s"], "A B")
    h = _positive(s["edge_m"], "edge in m")
    b = _positive(s["thickness_m"], "thickness in m")
    d = {
        n: _positive(x, "diffusivity in m²/s") for n, x in s["diffusivity_m2_s"].items()
    }

    # Fick flux D A Δc / h through each wetted face. One m³ is 1000 L.
    area = h * b
    volume = 1000 * h * area
    k = {n: 1000 * diffusivity * area / h for n, diffusivity in d.items()}
    # Guard both sides of projection. Rounding can erase an inadmissible excess.
    if not Fraction(1, 10) <= volume <= 2:
        raise ValueError("geometry requires 0.1 to 2 L per cell")
    if any(not Fraction(1, 10**8) <= x <= 1 for x in k.values()):
        raise ValueError("geometry requires 1e-8 to 1 L/s conductances")
    v64 = _binary(volume)
    k64 = {n: _binary(x) for n, x in k.items()}
    compiled = dict(draft, cell_volume_L=v64, conductance_L_s=k64)
    if compiled.get("model") == "tracer":
        field.admit(compiled)
    else:
        if d["A"] != d["B"]:
            raise ValueError("liquid fields require equal bulk diffusivities")
        instrument._transport(compiled)
        instrument._check_initial(compiled, volume)

    # A field uses rounded k and V separately. Report their effective rate
    # as a rational quotient, excluding rounding during the later integration.
    rate = {n: x / h**2 for n, x in d.items()}
    projected_rate = {n: Fraction(x) / Fraction(v64) for n, x in k64.items()}
    dimensions = {
        "center_distance_m": h,
        "thickness_m": b,
        "face_area_m2": area,
        "width_m": h * compiled["nx"],
        "height_m": h * compiled["ny"],
        "cell_volume_L": volume,
    }
    metadata = {
        **{name: _binary(value) for name, value in dimensions.items()},
        "conductance_L_s": k64,
        "exact": {
            **{name: str(value) for name, value in dimensions.items()},
            "diffusivity_m2_s": {n: str(x) for n, x in d.items()},
            "conductance_L_s": {n: str(x) for n, x in k.items()},
            "rate_per_s": {n: str(x) for n, x in rate.items()},
        },
        "projected_minus_exact": {
            "cell_volume_L": str(Fraction(v64) - volume),
            "conductance_L_s": {n: str(Fraction(k64[n]) - k[n]) for n in d},
            "rate_per_s": {n: str(projected_rate[n] - rate[n]) for n in d},
        },
    }
    return s, compiled, metadata


def admit(spec: dict) -> dict:
    """A private copy after geometry and delegated field admission."""
    return _prepare(spec)[0]


def compile_spec(spec: dict) -> dict:
    """The exact field declaration sent to the instrument dispatcher."""
    return _prepare(spec)[1]


def metrics(spec: dict) -> dict:
    """Check the projection and inspect dimensions before running a solve."""
    return _prepare(spec)[2]


def run(spec: dict) -> dict:
    """Dispatch a fully derived field and bind its receipt to the parent."""
    s, compiled, projection = _prepare(spec)
    source = _source()
    if source != _IMPORTED:
        raise ValueError("geometry source changed after import")
    child = instrument._child(compiled, instrument.run)
    if _source() != source:
        raise ValueError("source changed during execution")
    checks = child["verification"]
    verification = {
        "schema": "vitriol-geometry-receipt/1",
        "spec_sha256": core._sha(core.encode(s)),
        "source_sha256": source,
        "model_sha256": core._sha(core.encode([projection, checks["model_sha256"]])),
        "geometry": projection,
        "field_verification": checks,
        "disposition": checks["disposition"],
        "empirical": checks["empirical"],
        "uncertainty": checks["uncertainty"],
        "diffusivity": "SYNTHETIC",
        "scope": (
            "Uniform square cells. D is assumed. The field errors cover only "
            "the projected discrete problem, excluding input rounding, "
            "spatial truncation and physical model discrepancy."
        ),
    }
    record = {"spec": s, "result": child["result"], "verification": verification}
    verification["record_sha256"] = core._sha(core.encode(record))
    return field._snapshot(record)


def replay(record: dict, *, expected_sha256: str | None = None) -> dict:
    """Repeat dimensional derivation, field dispatch and canonical comparison."""
    saved = field._snapshot(record)
    core._fields(saved, "spec result verification")
    fresh = run(saved["spec"])
    if expected_sha256 is not None and (
        type(expected_sha256) is not str
        or fresh["verification"]["record_sha256"] != expected_sha256
    ):
        raise ValueError("external record pin mismatch")
    if core.encode(saved) != core.encode(fresh):
        raise ValueError("geometry record differs from recomputation")
    return fresh
