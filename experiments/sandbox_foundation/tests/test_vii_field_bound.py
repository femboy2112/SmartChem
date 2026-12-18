"""Independent switched field controls in vitriol/trajectory/field-preregister.md."""

from copy import deepcopy
from decimal import Decimal, localcontext
from fractions import Fraction as F

import pytest

from experiments.vitriol import core, field
from experiments.vitriol import field_bound as fb


def _pair():
    s = field.example()
    s.update(
        nx=2, ny=1, dt_s=0.125, initial_mol={"A": [0.0625, 0], "B": [0, 0], "S": [0, 0]},
        conductance_L_s={"A": 0.25, "B": 0}, reactive_cells=[], walls=[], valves=[[0, 1]],
        forward_s=0, reverse_s=0, dissolution_s=0, inlet_mol_s=[0, 0], outlet_L_s=[0, 0],
        stages=[{"steps": 2, "open": []}, {"steps": 3, "open": [[0, 1]]}, {"steps": 1, "open": []}],
    )
    return s


def _rehash(record):
    record["verification"].pop("record_sha256")
    record["verification"]["record_sha256"] = core._sha(core.encode(record))
    return record


@pytest.mark.parametrize("boundary", [False, True])
def test_all_faces_of_example_and_driven_variant(boundary):
    s = field.example()
    if boundary:
        s["inlet_mol_s"][0] = 0.0001
        s["outlet_L_s"][1] = 0.125
    record = field.run(s)
    cert = fb.certificate(s, record)
    assert cert["status"] == "ENCLOSED"
    assert cert["record_sha256"] == record["verification"]["record_sha256"]
    assert cert["uncertainty"] == "UNKNOWN" and cert["empirical"] == "UNVERIFIED"
    assert cert["max_state_error_upper_mol"] == max(f["state_error_upper_mol"] for f in cert["frames"]) > 0
    assert len(cert["frames"]) == 14
    for frame, proof in zip(record["result"]["frames"], cert["frames"], strict=True):
        assert all(proof[k] == frame[k] for k in ("index", "stage", "side", "step"))
        assert F(proof["reference_radius_mol"]) <= F("1e-12")
        upper = F(proof["state_error_upper_exact_mol"])
        assert upper <= F(proof["state_error_upper_mol"])
        assert frame["state_error_estimate_mol"] <= proof["state_error_upper_mol"] + 2e-13
        slack = 2 * F(proof["reference_radius_mol"]) + F("2e-13")
        assert abs(upper - F(frame["state_error_estimate_mol"])) <= slack
    end, start = cert["frames"][4:6]
    assert end["time_exact_s"] == start["time_exact_s"]
    assert end["stage_sha256"] != start["stage_sha256"]
    assert end["state_error_upper_exact_mol"] == start["state_error_upper_exact_mol"]


def test_exact_clock_and_analytic_two_cell_valve():
    s = _pair()
    record = field.run(s)
    cert = fb.certificate(s, record)
    with localcontext() as ctx:
        ctx.prec = 80
        for f, proof in zip(record["result"]["frames"], cert["frames"], strict=True):
            assert F(proof["time_exact_s"]) == F(f["step"], 8)
            active = min(3, max(0, f["step"] - 2))
            decay = (Decimal(-active) / 16).exp()
            bound = F(proof["state_error_upper_exact_mol"]) + F("1e-70")
            for x, target in zip(f["amounts_mol"]["A"], ((1 + decay) / 32, (1 - decay) / 32)):
                assert abs(F(x) - F(target)) <= bound
    s["stages"][1]["open"] = []
    static = field.run(s)
    assert fb.certificate(s, static)["max_state_error_upper_mol"] == 0


def test_immutable_experiment_record_and_certificate_replay():
    s = _pair()
    record = field.run(s)
    cert = fb.certificate(s, record)
    assert fb.verify_certificate(s, record, cert)
    for fieldname, value in (("max_state_error_upper_mol", 0), ("status", "PASS")):
        assert not fb.verify_certificate(s, record, {**cert, fieldname: value})
    altered = deepcopy(cert)
    altered["frames"][0]["index"] = False
    assert not fb.verify_certificate(s, record, altered)
    altered = deepcopy(cert)
    del altered["frames"][3]
    assert not fb.verify_certificate(s, record, altered)
    tampered = deepcopy(record)
    tampered["result"]["frames"][3]["amounts_mol"]["A"][0] += 1e-14
    with pytest.raises(ValueError):
        fb.certificate(s, _rehash(tampered))
    tampered = deepcopy(record)
    tampered["verification"]["source_sha256"] = "0" * 64
    with pytest.raises(ValueError):
        fb.certificate(s, _rehash(tampered))
    tampered = deepcopy(record)
    tampered["result"]["frames"].pop(3)
    with pytest.raises(ValueError):
        fb.certificate(s, _rehash(tampered))
    with pytest.raises(ValueError):
        fb.certificate({**s, "dt_s": 0.25}, record)


def test_resource_refusal_removes_the_entire_bound(monkeypatch):
    s = _pair()
    record = field.run(s)
    monkeypatch.setattr(fb, "_LIMIT", 1)
    receipt = fb.certificate(s, record)
    assert receipt["status"] == "INCOMPLETE_REFERENCE"
    assert receipt["max_state_error_upper_mol"] is None
    assert receipt["frames"] == []
    assert fb.verify_certificate(s, record, receipt)


@pytest.mark.parametrize("terms", [1, 64])
@pytest.mark.parametrize("rate,start", [
    (0, (1.0, 0.0)), (1, (0.0, 0.0)), (F(1, 3), (0.1, 0.2)),
    (F(1, 2**600), (1.0, 0.0)),
])
def test_exact_work_and_direct_fallback(terms, rate, start):
    matrix = ((-F(rate), F(0), F(0)), (F(rate), F(0), F(0)), (F(0), F(0), F(0)))
    fast, direct = fb._Action(matrix, F(1, 4)), fb._Action(matrix, F(1, 4), direct=True)
    used, base = fb._Work(), fb._Work()
    assert fast.apply(start, F("1e-14"), terms, used) == direct.apply(start, F("1e-14"), terms, base)
    assert used.products == base.products
    if rate == F(1, 2**600):
        assert fast.direct


def test_exact_sparse_action_for_entire_switched_trajectory():
    s = _pair()
    record = field.run(s)
    assert fb._bounds(s, record, direct=False) == fb._bounds(s, record, direct=True)


def test_nonbinary_clock_and_isolated_cell_with_volume_discriminator():
    s = _pair()
    s.update(
        nx=1, ny=3, dt_s=0.1, cell_volume_L=0.3, initial_mol={"A": [0.0625, 0, 0.03125],
                                                         "B": [0, 0, 0], "S": [0, 0, 0]},
        inlet_mol_s=[0] * 3, outlet_L_s=[0] * 3, walls=[[1, 2]], valves=[],
        stages=[{"steps": 3, "open": []}],
    )
    record = field.run(s)
    cert = fb.certificate(s, record)
    with localcontext() as ctx:
        ctx.prec = 80
        for row, f in zip(record["result"]["frames"], cert["frames"], strict=True):
            assert F(f["time_exact_s"]) == F(0.1) * row["step"]
            assert F(row["time_s"]) == F(f["time_exact_s"]) + F(f["clock_rounding_s"])
            t = Decimal.from_float(0.1) * row["step"]
            a = (1 + (-t / (2 * Decimal.from_float(0.3))).exp()) / 32
            upper = F(f["state_error_upper_exact_mol"]) + F("1e-70")
            expected = (a, Decimal("0.0625") - a, Decimal("0.03125"))
            for x, target in zip(row["amounts_mol"]["A"], expected, strict=True):
                assert abs(F(x) - F(target)) <= upper
        assert F(f["clock_rounding_s"]) != 0
        assert abs(F(a) - F((1 + (-t / 2).exp()) / 32)) > max(upper, F("1e-3"))


def test_maximum_admitted_cells_and_gaps_static_geometry():
    s = _pair()
    s.update(
        nx=6, ny=6, initial_mol={"A": [0.0625] + [0] * 35, "B": [0] * 36, "S": [0] * 36},
        conductance_L_s={"A": 0, "B": 0}, valves=[], inlet_mol_s=[0] * 36, outlet_L_s=[0] * 36,
        stages=[{"steps": 24, "open": []}],
    )
    record = field.run(s)
    cert = fb.certificate(s, record)
    assert len(cert["frames"]) == 25
    assert cert["max_state_error_upper_mol"] == 0
    assert cert["products"] == 0
