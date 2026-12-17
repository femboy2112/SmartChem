"""Geometry admission, scaling, independent modes and hostile replay."""

import hashlib
import math
from copy import deepcopy
from fractions import Fraction

import numpy as np
import pytest

from experiments.sandbox_foundation import reactive_grid_xxv as grid
from experiments.vitriol import core, geometry, instrument


def _strip(n=2, h=0.1, thickness=0.04, diffusivity=0.001):
    s = geometry.example()
    s.update(
        edge_m=h,
        thickness_m=thickness,
        diffusivity_m2_s={"A": diffusivity, "B": diffusivity},
    )
    s["field"].update(
        nx=n,
        ny=1,
        scheme="monolithic",
        dt_s=0.125,
        initial_mol={"A": [0.02] + [0] * (n - 1), "B": [0] * n, "S": [0] * n},
        walls=[],
        valves=[],
        reactive_cells=[],
        forward_s=0,
        reverse_s=0,
        dissolution_s=0,
        inlet_mol_s=[0] * n,
        outlet_L_s=[0] * n,
        stages=[{"steps": 8, "open": []}],
    )
    return s


def test_exact_decimal_projection_and_separate_binary64_correction():
    s = _strip(3, 0.06, 0.17, 0.00071)
    h = Fraction(6, 100)
    thickness = Fraction(17, 100)
    d = Fraction(71, 100000)
    area = h * thickness
    vol = h * area * 1000
    k = 1000 * d * area / h
    m = geometry.metrics(s)
    wire = geometry.compile_spec(s)
    assert m["face_area_m2"] == float(area)
    assert m["center_distance_m"] == float(h)
    assert m["width_m"] == float(3 * h)
    assert m["height_m"] == float(h)
    assert Fraction(m["exact"]["cell_volume_L"]) == vol == Fraction(612, 1000)
    assert Fraction(m["exact"]["conductance_L_s"]["A"]) == k == Fraction(1207, 10000)
    assert Fraction(m["exact"]["rate_per_s"]["A"]) == d / h**2
    correction = m["projected_minus_exact"]
    v64 = Fraction(wire["cell_volume_L"])
    k64 = Fraction(wire["conductance_L_s"]["A"])
    assert v64 != vol and v64 == vol + Fraction(correction["cell_volume_L"])
    assert k64 != k and k64 == k + Fraction(correction["conductance_L_s"]["A"])
    assert k64 / v64 == d / h**2 + Fraction(correction["rate_per_s"]["A"])
    prior = grid.DerivedConductance(
        float(d),
        float(area),
        float(h),
        grid.UNVERIFIED,
        "assumed synthetic fixture",
        298.15,
    )
    assert wire["conductance_L_s"]["A"] == pytest.approx(prior.k_Lps, rel=2e-15, abs=0)


def test_exact_bounds_survive_rounded_aliases():
    assert geometry.metrics(_strip(thickness=0.01))["cell_volume_L"] == 0.1
    assert geometry.metrics(_strip(thickness=0.2))["cell_volume_L"] == 2.0
    assert (
        geometry.metrics(_strip(thickness=0.1, diffusivity=1e-10))["conductance_L_s"][
            "A"
        ]
        == 1e-8
    )
    assert (
        geometry.metrics(_strip(thickness=0.1, diffusivity=0.01))["conductance_L_s"][
            "A"
        ]
        == 1
    )
    s = _strip(thickness=0.15, diffusivity=0.006666666666666667)
    excess = Fraction(str(s["diffusivity_m2_s"]["A"])) * 150
    assert excess > 1 and float(excess) == 1
    with pytest.raises(ValueError, match="conductances"):
        geometry.admit(s)


@pytest.mark.parametrize(
    ("h", "b", "d", "decay"),
    [
        (0.1, 0.04, 0.001, 0.2),
        (0.1, 0.08, 0.001, 0.2),
        (0.2, 0.04, 0.001, 0.05),
        (0.1, 0.04, 0.002, 0.4),
    ],
)
def test_difference_mode_scaling(h, b, d, decay):
    r = geometry.run(_strip(2, h, b, d))
    diffs = []
    for f in r["result"]["frames"]:
        mode = 0.01 * math.exp(-decay * f["time_s"])
        diffs.extend(
            abs(np.asarray(f["amounts_mol"]["A"]) - [0.01 + mode, 0.01 - mode])
        )
    print("two-cell h,b,D", h, b, d, "max discrepancy mol", max(diffs))
    assert max(diffs) <= 2e-9


def test_length_preserving_refinement_with_variable_strip_width():
    errors = []
    for n in (2, 4, 8):
        h = 0.4 / n
        d = 0.0032
        s = _strip(n, h, 0.04, d)
        mode = np.cos(np.pi * (np.arange(n) + 0.5) / n)
        volume = 1000 * h * h * 0.04
        s["field"]["initial_mol"]["A"] = (volume * (0.02 + 0.01 * mode)).tolist()
        result = geometry.run(s)["result"]
        amounts = np.asarray(result["frames"][-1]["amounts_mol"]["A"])
        discrete_rate = 4 * d * (math.sin(math.pi / (2 * n)) / h) ** 2
        expected = volume * (0.02 + 0.01 * math.exp(-discrete_rate) * mode)
        np.testing.assert_allclose(amounts, expected, rtol=0, atol=2e-9)
        continuum = 0.02 + 0.01 * math.exp(-d * (math.pi / 0.4) ** 2) * mode
        errors.append(float(np.sqrt(np.mean((amounts / volume - continuum) ** 2))))
    print("0.4 m strip n=2,4,8 RMS discrepancies mol/L", errors)
    assert 3 < errors[0] / errors[1] < 4.5
    assert 3 < errors[1] / errors[2] < 4.5


@pytest.mark.parametrize("model", ["tracer", "acetate-ideal", "acetate-davies"])
def test_geometry_delegates_every_field_law_and_receipt(model):
    s = _strip()
    s["field"]["model"] = model
    s["field"]["initial_mol"].update(A=[0.005, 0], B=[0, 0.001])
    s["field"]["stages"][0]["steps"] = 1
    direct = instrument.run(
        dict(s["field"], cell_volume_L=0.4, conductance_L_s={"A": 0.04, "B": 0.04})
    )
    r = geometry.run(s)
    v = r["verification"]
    assert core.encode(r["result"]) == core.encode(direct["result"])
    assert core.encode(v["field_verification"]) == core.encode(direct["verification"])
    assert v["empirical"] == "UNVERIFIED"
    assert v["uncertainty"] == "UNKNOWN"
    assert v["diffusivity"] == "SYNTHETIC"
    assert ("aqueous" in r["result"]["frames"][0]) == (model != "tracer")


def test_geometry_collisions_and_mutated_replay():
    s = _strip()
    s["field"]["stages"][0]["steps"] = 1
    twin = _strip(2, 0.2, 0.01, 0.004)
    twin["field"]["stages"][0]["steps"] = 1
    assert core.encode(geometry.compile_spec(s)) == core.encode(
        geometry.compile_spec(twin)
    )
    r = geometry.run(s)
    other = geometry.run(twin)
    v = r["verification"]
    assert core.encode(v["field_verification"]) == core.encode(
        other["verification"]["field_verification"]
    )
    assert all(
        v[k] != other["verification"][k]
        for k in ("model_sha256", "spec_sha256", "record_sha256")
    )
    assert geometry.replay(r, expected_sha256=v["record_sha256"]) == r
    with pytest.raises(ValueError, match="external"):
        geometry.replay(other, expected_sha256=v["record_sha256"])
    for path, replacement in (
        (("spec", "thickness_m"), 0.08),
        (("verification", "source_sha256"), "0" * 64),
        (("verification", "geometry", "face_area_m2"), 1.0),
        (("verification", "geometry", "exact", "rate_per_s", "A"), "7"),
        (("verification", "field_verification", "record_sha256"), "0" * 64),
        (("result", "frames", 0, "faces", 0, "flux_mol_s", "A"), 0.0),
    ):
        forged = deepcopy(r)
        target = forged
        for key in path[:-1]:
            target = target[key]
        assert target[path[-1]] != replacement
        target[path[-1]] = replacement
        del forged["verification"]["record_sha256"]
        forged["verification"]["record_sha256"] = hashlib.sha256(
            core.encode(forged)
        ).hexdigest()
        with pytest.raises(ValueError, match="recomputation"):
            geometry.replay(forged)


@pytest.mark.parametrize(
    ("key", "bad"),
    [
        ("edge_m", False),
        ("edge_m", 0),
        ("edge_m", -0.2),
        ("edge_m", 1e-100),
        ("edge_m", float("inf")),
        ("thickness_m", float("nan")),
        ("thickness_m", 0.5),
        ("schema", "code"),
        ("field", {"schema": "vitriol/1"}),
        ("diffusivity_m2_s", {"A": 0, "B": 0.001}),
        ("diffusivity_m2_s", {"A": 0.001, "B": 1e-11}),
        ("diffusivity_m2_s", {"A": 0.001, "B": 0.001, "S": 0.001}),
        ("operator", "user-defined"),
        ("heat_W", 2),
        ("face_area_m2", 0.002),
    ],
)
def test_refuse_unknown_dimensions_and_models(key, bad):
    s = _strip()
    s[key] = bad
    with pytest.raises(ValueError):
        geometry.admit(s)


@pytest.mark.parametrize(
    ("key", "bad"),
    [
        ("model", "custom"),
        ("temperature_K", 340),
        ("walls", [[1, 0]]),
        ("cell_volume_L", 0.4),
        ("conductance_L_s", {"A": 0.04, "B": 0.04}),
    ],
)
def test_refuse_field_override_before_dispatch(key, bad, monkeypatch):
    s = _strip()
    s["field"][key] = bad
    monkeypatch.setattr(
        instrument, "run", lambda *_: pytest.fail("dispatched invalid input")
    )
    with pytest.raises(ValueError):
        geometry.run(s)


def test_refuse_incompatible_liquid_transport_and_stale_sources(monkeypatch):
    s = geometry.example()
    s["field"]["model"] = "acetate-ideal"
    with pytest.raises(ValueError, match="equal bulk"):
        geometry.compile_spec(s)
    s["diffusivity_m2_s"]["B"] = s["diffusivity_m2_s"]["A"]
    with pytest.raises(ValueError, match="liquid"):
        geometry.compile_spec(s)
    monkeypatch.setattr(instrument, "_IMPORTED", "stale")
    with pytest.raises(ValueError, match="source changed"):
        geometry.run(_strip())
