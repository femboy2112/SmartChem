"""Independent acetate/carbonate challenges registered before comparison."""

from copy import deepcopy
from decimal import Decimal as D
from decimal import localcontext
from fractions import Fraction as F

import pytest

from experiments.vitriol import aqueous_certificate as ac
from experiments.vitriol import core, field_bound, instrument

LAWS = ("acetate-ideal", "acetate-davies")


def _decimal(a, b, model, wrong_divalent=False):
    # Independent route. Use hydrogen *activity* as the unknown, partition
    # by successive ratios, and iterate the ionic sum over charged species.
    ka, k1, k2, kw = map(D.from_float, (1.75e-5, 10**-6.35, 10**-10.33, 1e-14))
    g = D(1)
    for _ in range(40):
        lo, hi = D("1e-18"), D(1)
        for _ in range(190):
            t = (lo + hi) / 2
            h, oh = t / g, kw / (g * t)
            acetate = a / (1 + t * g / ka)
            mono = k1 / (t * g)
            di = mono * k2 / (t * (1 if wrong_divalent else g**3))
            neutral = b / (1 + mono + di)
            y, z = neutral * mono, neutral * di
            if h + b > acetate + oh + y + 2 * z:
                hi = t
            else:
                lo = t
        ionic = (h + oh + acetate + y + 4 * z + b) / 2
        update = D(1)
        if model == "acetate-davies":
            u = ionic.sqrt()
            update = D(10) ** (-D.from_float(0.509) * (u / (1 + u) - D.from_float(0.3) * ionic))
        if abs(update - g) < D("1e-46"):
            return h, ionic, -t.log10(), -h.log10()
        g = update
    raise AssertionError("independent decimal iteration budget exhausted")


def _pair(model):
    s = instrument.aqueous_example()
    s.update(
        nx=2, ny=1, dt_s=0.25, model=model, cell_volume_L=0.5,
        initial_mol={"A": [0.004, 0], "B": [0, 0.003], "S": [0, 0]},
        conductance_L_s={"A": 0.125, "B": 0.125}, valves=[[0, 1]], walls=[],
        stages=[{"steps": 1, "open": []}, {"steps": 2, "open": [[0, 1]]}],
        inlet_mol_s=[0, 0], outlet_L_s=[0, 0],
    )
    return s


@pytest.mark.parametrize("model", LAWS)
@pytest.mark.parametrize("a,b", [(0., 0.), (0.01, 0.), (0., 0.01), (0.01, 0.01),
                                  (0.0001, 0.02), (0.025, 0.025)])
def test_box_contains_independent_root(model, a, b):
    with localcontext() as ctx:
        ctx.prec = 60
        expected = _decimal(D.from_float(a), D.from_float(b), model)
        observed = tuple(map(float, expected))
        box = ac._box(model, (F(a), F(a)), (F(b), F(b)), observed, F("1e-9"))
        assert box is not None
        for true, (lo, hi) in zip(expected, box, strict=True):
            assert lo - F("1e-36") <= F(true) <= hi + F("1e-36")


@pytest.mark.parametrize("model", LAWS)
def test_switch_conditioning_and_unsplit_transport_are_distinct(model):
    spec = _pair(model)
    record = instrument.run(spec)
    receipt = ac.certificate(spec, record)
    assert ac.verify_certificate(spec, record, receipt)
    assert receipt["empirical"] == "UNVERIFIED"
    assert receipt["conditional"]["max_error_pH"] <= 1e-8
    with localcontext() as ctx:
        ctx.prec = 60
        for lane in ("conditional", "propagated"):
            result = receipt[lane]
            assert result["status"] == "ENCLOSED"
            assert len(result["frames"]) == 5
            for frame, proof in zip(record["result"]["frames"], result["frames"], strict=True):
                assert all(frame[k] == proof[k] for k in ("index", "stage", "side", "step"))
                for i, sign in enumerate((1, -1)):
                    if lane == "conditional":
                        a, b = [2 * D.from_float(frame["amounts_mol"][k][i]) for k in "AB"]
                    else:
                        u = max(0, frame["step"] - 1)
                        decay = (-D(u) / 8).exp()
                        a = D.from_float(0.004) * (1 + sign * decay)
                        b = D.from_float(0.003) * (1 - sign * decay)
                    _, _, p, q = _decimal(a, b, model)
                    for name, true in (("activity", p), ("concentration", q)):
                        got = frame["aqueous"]["pH_" + name][i]
                        bound = proof[name + "_error_pH"][i]
                        assert abs(F(got) - F(true)) <= F(bound) + F("1e-36")
                        assert bound <= result["max_error_pH"]


def test_source_charge_sign_contraction_and_wrong_divalent_or_activity_label():
    q = ac._charge
    assert q(F("1e-9"), F(1), F(0), F(0)) < 0 < q(F("1e-6"), F(1), F(0), F(0))
    with localcontext() as ctx:
        ctx.prec = 60
        bound = 6 * D.from_float(0.509) * D(10).ln() / 8
        assert F(bound) <= ac._LIPSCHITZ < 1
        for j in range(1, 1001):
            ionic = D(j) / 2000
            r = ionic.sqrt()
            assert abs(r / (2 * (1 + r)**2) - D.from_float(0.3) * ionic) <= D(1) / 8
        true = _decimal(D(0), D.from_float(0.01), LAWS[1])
        wrong = _decimal(D(0), D.from_float(0.01), LAWS[1], wrong_divalent=True)
        assert abs(true[2] - wrong[2]) > D("1e-4")
        assert abs(true[2] - true[3]) > D("1e-4")
        obs = tuple(map(float, wrong))
        assert ac._box(LAWS[1], (F(0), F(0)), (F(0.01), F(0.01)), obs, F("1e-9")) is None


@pytest.mark.parametrize("h,ionic", [(1e-8, 1e-7), (1e-7, 0.51), (1e-7, 0), (0, 1e-7)])
def test_bad_water_or_ionic_root_cannot_pass(h, ionic):
    zero = (F(0), F(0))
    assert ac._box(LAWS[1], zero, zero, (h, ionic, 7., 7.), F("1e-9")) is None


def test_rehashed_wrong_model_or_field_and_unavailable_reference(monkeypatch):
    spec = _pair(LAWS[1])
    record = instrument.run(spec)
    with pytest.raises(ValueError):
        ac.certificate(_pair(LAWS[0]), record)
    with pytest.raises(ValueError):
        ac.certificate({**spec, "nx": True}, record)
    with pytest.raises(ValueError):
        ac.certificate({**spec, "model": "tracer"}, record)
    for action in ("swap", "missing"):
        changed = deepcopy(record)
        frames = changed["result"]["frames"]
        if action == "swap":
            aq = frames[0]["aqueous"]
            aq["pH_activity"], aq["pH_concentration"] = aq["pH_concentration"], aq["pH_activity"]
        else:
            frames.pop(2)
        del changed["verification"]["record_sha256"]
        changed["verification"]["record_sha256"] = core._sha(core.encode(changed))
        with pytest.raises(ValueError):
            ac.certificate(spec, changed)
    monkeypatch.setattr(field_bound, "_LIMIT", 1)
    receipt = ac.certificate(spec, record)
    assert receipt["conditional"]["status"] == "ENCLOSED"
    assert receipt["propagated"]["status"] == "INCOMPLETE_REFERENCE"
    assert receipt["propagated"]["max_error_pH"] is None and not receipt["propagated"]["frames"]
    receipt["conditional"]["frames"][0]["activity_error_pH"][0] = False
    assert not ac.verify_certificate(spec, record, receipt)


@pytest.mark.parametrize("model", LAWS)
@pytest.mark.parametrize("a,b", [(0., 0.), (0.01, 0.), (0., 0.01), (0.01, 0.01),
                                  (0.0001, 0.02), (0.025, 0.025)])
def test_certify_the_production_seed_under_low_external_decimal_precision(model, a, b):
    op = instrument.eq.MixedAcetateCarbonateEquilibriumOperator(activity_model=instrument._LAWS[model])
    concentrations, diagnostics = instrument._cell(op, 1., a, b)
    seed = (concentrations["H+"], diagnostics["ionic_strength_M"],
            diagnostics["pH_activity"], diagnostics["pH_concentration"])
    box = ac._box(model, (F(a), F(a)), (F(b), F(b)), seed, F("1e-9"))
    assert box is not None
    with localcontext() as ctx:
        ctx.prec = 5
        assert box == ac._box(model, (F(a), F(a)), (F(b), F(b)), seed, F("1e-9"))
    with localcontext() as ctx:
        ctx.prec = 60
        reference = _decimal(D.from_float(a), D.from_float(b), model)
        for true, (lo, hi) in zip(reference, box, strict=True):
            assert lo - F("1e-36") <= F(true) <= hi + F("1e-36")
        for p, ends in zip(seed[2:], box[2:], strict=True):
            assert max(abs(F(p) - e) for e in ends) <= F("1e-8")


def test_small_residual_does_not_certify_water_ph():
    h = F("1.0001e-7")
    assert abs(ac._charge(h, F(1), F(0), F(0))) < F("1e-10")
    assert abs(-D("1.0001e-7").log10() - 7) > D("1e-8")
    zero = (F(0), F(0))
    assert ac._box(LAWS[0], zero, zero, (float(h), 1e-7, 7., 7.), F("1e-9")) is None


def test_changed_ph_with_unchanged_seed_fails_every_frame_disposition():
    spec = _pair(LAWS[1])
    frames = instrument.run(spec)["result"]["frames"]
    aq = frames[-1]["aqueous"]
    aq["pH_activity"], aq["pH_concentration"] = aq["pH_concentration"], aq["pH_activity"]
    result = ac._lane(spec, frames)
    assert result["status"] == "INCOMPLETE_REFERENCE" and not result["frames"]
    assert "tolerance exceeded" in result["reason"]
