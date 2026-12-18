"""Fixed controls, USGS freshwater equations only. No measured outcomes."""

import hashlib
import json
from decimal import ROUND_FLOOR, localcontext
from fractions import Fraction as F
from pathlib import Path

import pytest

from experiments.sandbox_foundation.air_saturation import evaluate, verify

REF = Path(__file__).resolve().parents[3] / "docs/research/vitriol/air/reference.json"
T = ("0", "1.15", "11.7", "23.25", "39.9", "40")
P = ("0.5", "0.764", "1.0", "1.062", "1.1")


def spec(t=T, p=P):
    return {
        "schema": "air-saturation/1",
        "gas": "ordinary_air_water_vapor_saturated",
        "medium": "pure_water",
        "salinity_ppt": "0",
        "temperature_C": [t[0], t[-1]],
        "barometric_pressure_atm": [p[0], p[-1]],
    }


def bounds(record):
    return tuple(map(F, record["oxygen_mg_L"]))


def test_reference_points_and_box():
    raw = REF.read_bytes()
    assert (
        hashlib.sha256(raw).hexdigest()
        == "20d57d7de95cafb28f275060ec5bd711b648ec06d586ed8c41a3a85334a6beef"
    )
    rows = json.loads(raw)
    expected = {(F(t), F(p)) for t in T for p in P}
    assert len(rows) == 30 and {(F(r["t"]), F(r["P"])) for r in rows} == expected
    lower, upper = bounds(evaluate(spec()))
    points = {}
    for row in rows:
        t, p = row["t"], row["P"]
        x = spec([t], [p])
        record = evaluate(x)
        lo, hi = bounds(record)
        want = F(row["mg_L"])
        assert lower <= lo <= want <= hi <= upper
        assert hi - lo <= F("1e-30")
        assert verify(x, record)
        assert want * F("0.21") < lo
        points[F(t), F(p)] = lo, hi
    assert lower == points[40, F("0.5")][0]
    assert upper == points[0, F("1.1")][1]
    for t in map(F, T):
        # At unit pressure Fp = 1. At 0.5 atm scaling that result by P
        # and omitting the wet-air and virial correction overpredicts.
        assert points[t, 1][0] / 2 > points[t, F("0.5")][1]


def test_directed_rounding_isolated_and_inputs_preserved():
    request = spec(["1.15", "23.25"], ["0.764", "1.062"])
    before = evaluate(request)
    with localcontext() as ctx:
        ctx.prec, ctx.rounding = 3, ROUND_FLOOR
        assert evaluate(request) == before
    request["temperature_C"][0] = "0"
    assert before["input"]["temperature_C"][0] == "1.15"
    assert not verify(request, before)
    assert not verify(spec(), before)


@pytest.mark.parametrize(
    "key,bad",
    [
        ("temperature_C", ["0", "40.000000000001"]),
        ("temperature_C", ["273.15", "300"]),
        ("temperature_C", ["-0.01", "1"]),
        ("temperature_C", ["39.9", "1.15"]),
        ("temperature_C", ["NaN", "4"]),
        ("temperature_C", [0.0, 2.0]),
        ("temperature_C", ["0", "1e-20000"]),
        ("temperature_C", [True, False]),
        ("temperature_C", ["0" * 5000, "1"]),
        ("temperature_C", ["20"]),
        ("barometric_pressure_atm", ["1013.25", "1013.25"]),
        ("barometric_pressure_atm", ["0.49", "0.51"]),
        ("barometric_pressure_atm", ["1.1", "1.2"]),
        ("barometric_pressure_atm", ["1", "0.99"]),
        ("gas", "pure_oxygen"),
        ("medium", "brine"),
        ("salinity_ppt", "0.01"),
        ("salinity_ppt", 0),
        ("u_model", "0"),
    ],
)
def test_domain(key, bad):
    with pytest.raises(ValueError):
        evaluate(dict(spec(), **{key: bad}))


@pytest.mark.parametrize(
    "field", ["empirical", "source", "oxygen_mg_L", "input", "schema"]
)
def test_replay_is_bound_to_both_input_and_method(field):
    request = spec()
    r = evaluate(request)
    assert r["empirical"] == "UNVERIFIED"
    r[field] = "VALIDATED"
    assert not verify(request, r)


def test_pressure_and_temperature_order():
    # Exact Bernstein coefficients for T^5 times the log-baseline derivative.
    a, b = F("273.15"), F("313.15")

    def n(k):
        return (
            -1575701 * k**3 / 10
            + 2 * 66423080 * k**2
            - 3 * 12438000000 * k
            + 4 * 862194900000
        )

    def d(k):
        return -3 * 1575701 * k**2 / 10 + 4 * 66423080 * k - 3 * 12438000000

    coeff = (n(a), n(a) + 40 * d(a) / 3, n(b) - 40 * d(b) / 3, n(b))
    assert max(coeff) / b**5 < F("-0.013")
    # u increasing, u(40) < exp(-2.6) < .08 by a positive series lower bound.
    assert F("11.8571") - F("3840.70") / b - 216961 / b**2 < F("-2.6")
    import math

    assert sum(F("2.6") ** i / math.factorial(i) for i in range(9)) > F("12.5")
    umax = F("0.08")
    du = umax * (F("3840.70") / a**2 + 2 * 216961 / a**3)
    assert du < F("0.006")
    assert F("0.1") * (du / (1 - umax) ** 2 + F("0.000015") / F("0.99")) < F("0.001")
    assert 1 - 2 * F("1.1") * F("0.001") > 0


def test_cli_uses_the_same_pressure_and_temperature_request(monkeypatch, capsys):
    from experiments.sandbox_foundation.air_saturation.__main__ import main

    args = ["air", "--temperature-C", "1.15", "11.7", "--pressure-atm", "0.5", "1.062"]
    monkeypatch.setattr("sys.argv", args)
    main()
    assert verify(
        spec(["1.15", "11.7"], ["0.5", "1.062"]), json.loads(capsys.readouterr().out)
    )
    args[-1] = "760"
    with pytest.raises(SystemExit) as failure:
        main()
    assert failure.value.code == 2
    assert not capsys.readouterr().out


def test_virial_only_mutant_omitting_vapor_pressure_discriminates():
    for ts in T:
        t = F(ts)
        th = F(".000975") - F(".00001426") * t + F(".00000006436") * t * t
        unit_min, unit_max = bounds(evaluate(spec([ts], ["1"])))
        for ps in P:
            p = F(ps)
            lo, hi = bounds(evaluate(spec([ts], [ps])))
            dry = p * (1 - th * p) / (1 - th)
            if p < 1:
                assert dry * unit_min > hi
            elif p > 1:
                assert dry * unit_max < lo
            else:
                assert dry == 1 and (unit_min, unit_max) == (lo, hi)


@pytest.mark.parametrize(
    "args",
    [
        "--t 1.15 11.7 --pressure-atm 0.5 1.062",
        "--temperature-C 1.15 11.7 --p 0.5 1.062",
        "--temperature-C 273.15 300 --temperature-C 1.15 11.7 --pressure-atm 0.5 1.062",
        "--temperature-C 1.15 11.7 --pressure-atm 760 760 --pressure-atm 0.5 1.062",
    ],
)
def test_reject_ambiguous_cli_quantities(args, monkeypatch, capsys):
    from experiments.sandbox_foundation.air_saturation.__main__ import main

    monkeypatch.setattr("sys.argv", ["air", *args.split()])
    with pytest.raises(SystemExit) as failure:
        main()
    assert failure.value.code == 2
    assert not capsys.readouterr().out


def test_implementation_change_cannot_restamp_a_loaded_solver(tmp_path):
    from importlib.util import module_from_spec, spec_from_file_location

    from experiments.sandbox_foundation import air_saturation

    original = Path(air_saturation.__file__).read_bytes()
    copy = tmp_path / "air_copy.py"
    copy.write_bytes(original)
    module_spec = spec_from_file_location("air_copy", copy)
    model = module_from_spec(module_spec)
    module_spec.loader.exec_module(model)
    request = spec()
    saved = model.evaluate(request)
    assert model.verify(request, saved)
    # Change only a copy. A live Python process still has the old solver.
    changed = original.replace(b"_PLACES = 36", b"_PLACES = 35\n")
    assert changed != original
    copy.write_bytes(changed)
    saved["source"]["implementation_sha256"] = hashlib.sha256(changed).hexdigest()
    assert not model.verify(request, saved)
    with pytest.raises(ValueError, match="implementation"):
        model.evaluate(request)
    copy.unlink()
    assert not model.verify(request, saved)
