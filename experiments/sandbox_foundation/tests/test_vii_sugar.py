"""Independent in-gram controls for the pure sucrose and water lookup."""

from copy import deepcopy
from decimal import Decimal
from fractions import Fraction
from math import inf, nan

import pytest

from experiments.vitriol import core, sugar, world

# C440 p. 676, Table 135 Herzfeld column (also Table 134 column 3).
# The same study is repeated here. It provides no independent physical check.
_ROWS = {10: "190.5", 20: "203.9", 30: "219.5", 40: "238.1", 50: "260.4", 60: "287.3"}


def _spec(*steps, water=50, stock=120, temp=20):
    return {
        "schema": "vitriol-sugar/1",
        "temperature_c": temp,
        "water_g": water,
        "sugar_g": stock,
        "steps": list(steps),
    }


def _at(temp):
    return {"op": "temperature", "value": temp}


def _split(which):
    return {"op": "separate", "keep": which}


def _add(name, grams):
    return {"op": name, "value": grams}


def _check_branch(reported, expected):
    if expected is None:
        assert reported is None
        return
    water, sugar_g, temp = expected
    saturation = Fraction(_ROWS[temp]) * water / 100
    dry = max(sugar_g - saturation, 0)
    assert reported["temperature_c"] == temp
    for name, amount in [("water", water), ("dissolved", sugar_g - dry), ("crystals", dry)]:
        assert Fraction(str(reported[name + "_g"])) == amount
        assert reported["exact_mg"][name] == amount * 1000


def _check_history(spec):
    """Track two independent stock registers in rational grams and a focus bit."""
    result = sugar.run(spec)
    frames = result["result"]["frames"]
    assert len(frames) == len(spec["steps"]) + 1
    focus = 0
    vessels = [[spec["water_g"], Fraction(spec["sugar_g"]), spec["temperature_c"]], None]
    totals = vessels[0][:2]
    for step, frame in zip([None, *spec["steps"]], frames, strict=True):
        if step:
            current = vessels[focus]
            op = step["op"]
            if op == "separate":
                water, total, temp = current
                wet = water * Fraction(_ROWS[temp]) / 100
                assert 0 < wet < total
                vessels = [[water, wet, temp], [0, total - wet, temp]]
                focus = int(step["keep"] == "crystals")
            elif op == "swap":
                focus = 1 - focus
            elif op == "recombine":
                for i in range(2):
                    current[i] += vessels[1 - focus][i]
                vessels[1 - focus] = None
            elif op == "temperature":
                current[2] = step["value"]
            else:
                i = ("water", "sugar").index(op)
                current[i] += step["value"]
                totals[i] += step["value"]
        _check_branch(frame["active"], vessels[focus])
        _check_branch(frame["saved"], vessels[1 - focus])
        exact = [b["exact_mg"] for b in (frame["active"], frame["saved"]) if b is not None]
        assert sum(b["water"] for b in exact) == totals[0] * 1000
        assert sum(b["dissolved"] + b["crystals"] for b in exact) == totals[1] * 1000
    return frames


def test_first_run_and_playground_path():
    assert sugar.example() == _spec()
    catalog = sugar.catalog()
    assert catalog["temperatures_c"] == list(_ROWS)
    assert catalog["empirical"] == "UNVERIFIED" and catalog["uncertainty"] == "UNKNOWN"
    catalog["temperatures_c"].clear()
    assert sugar.catalog()["temperatures_c"] == list(_ROWS)
    frames = _check_history(_spec(_at(50), _at(10), _split("liquid")))
    assert [x["active"]["crystals_g"] for x in frames] == [18.05, 0, 24.75, 0]
    assert frames[-1]["saved"]["crystals_g"] == 24.75
    assert frames[-1]["active"]["dissolved_g"] == 95.25


@pytest.mark.parametrize("temp", list(_ROWS))
@pytest.mark.parametrize("water", [1, 100, 127])
def test_lookup_denominator_and_decimal_rows(temp, water):
    frame = sugar.run(_spec(temp=temp, water=water, stock=500))["result"]["frames"][0]
    amount = Decimal(_ROWS[temp]) * water / 100
    assert Decimal(str(frame["active"]["dissolved_g"])) == amount
    assert Decimal(str(frame["active"]["crystals_g"])) == 500 - amount


@pytest.mark.parametrize("keep", ["liquid", "crystals"])
@pytest.mark.parametrize("temp", list(_ROWS))
def test_two_stocks_and_unequal_temperatures(keep, temp):
    # A non-integral phase amount must survive both a split and a later transfer.
    other = 60 if temp != 60 else 10
    spec = _spec(
        _split(keep), _at(other), _add("water", 7), {"op": "swap"},
        _add("sugar", 18), {"op": "recombine"}, _split("crystals"),
        {"op": "swap"}, {"op": "swap"}, {"op": "recombine"},
        water=47, stock=213, temp=temp,
    )
    frames = _check_history(spec)
    assert frames[3]["saved"] == frames[1]["saved"]
    assert frames[4]["active"]["temperature_c"] == temp
    assert frames[6]["active"]["temperature_c"] == temp
    assert frames[6]["saved"] is None


@pytest.mark.parametrize("stock", [380, 381, 382])
def test_exact_saturation_threshold(stock):
    frames = _check_history(_spec(stock=stock, water=200, temp=10))
    assert frames[0]["active"]["crystals_g"] == max(0, stock - 381)
    if stock <= 381:
        with pytest.raises(ValueError):
            sugar.run(_spec(_split("liquid"), stock=stock, water=200, temp=10))
    else:
        _check_history(_spec(_split("liquid"), stock=stock, water=200, temp=10))


def test_order_of_addition_and_separation_matters():
    first = _check_history(_spec(_split("liquid"), _add("water", 3)))
    second = _check_history(_spec(_add("water", 3), _split("liquid")))
    assert first[-1]["saved"]["crystals_g"] == 18.05
    assert second[-1]["saved"]["crystals_g"] == 11.933
    assert first[-1]["active"]["water_g"] == second[-1]["active"]["water_g"]


def test_dry_stock_pure_water_and_bounds():
    _check_history(_spec(_at(60), _add("water", 1), water=0))
    _check_history(_spec(_add("sugar", 1), stock=0))
    _check_history(_spec(*([_add("sugar", 100)] * 24), water=500, stock=500))
    with pytest.raises(ValueError):
        sugar.run(_spec(*([_add("sugar", 1)] * 25)))


@pytest.mark.parametrize("spec", [
    _spec(water=0, stock=0), _spec(water=-1), _spec(stock=501), _spec(water=501),
    _spec(water=True), _spec(temp=20.0), _spec(water=1.1), _spec(water=nan),
    _spec(temp=inf), _spec(temp=25), _spec(temp=0), _spec(temp=70),
    _spec(_at(70)), _spec(_at(25)), _spec(_at(20)), _spec(_at(False)),
    _spec(_add("water", 0)), _spec(_add("water", True)), _spec(_add("sugar", -1)),
    _spec(_add("sugar", 101)), _spec(_add("sugar", "7")), _spec(_add("dye", 1)),
    _spec(_split("crystals"), _split("liquid")), _spec(_split("crystals"), _add("water", 1),
                                                         _split("liquid")),
    _spec(_split("liquid"), water=0), _spec(_split("solid")), _spec({"op": "swap"}),
    _spec({"op": "recombine"}), _spec({"op": "swap", "value": 1}),
    _spec({"op": "temperature"}), _spec({"op": "temperature", "value": 40, "unit": "K"}),
    _spec({"op": "separate"}), _spec({"op": ["water"]}), _spec({}), _spec(None),
    dict(_spec(), schema="vitriol-sugar/2"), dict(_spec(), material="salt"),
    dict(_spec(), steps={}), dict(_spec(), steps=None), dict(_spec(), steps=()),
])
def test_refuse_outside_scope(spec):
    with pytest.raises(ValueError):
        sugar.run(spec)


def test_guard_decoder_and_aliases():
    with pytest.raises(ValueError):
        world.decode(b'{"steps":[],"steps":[{}]}')
    with pytest.raises(ValueError):
        world.decode(b'{"water_g":0.123456789123456789}')
    circular = []
    circular.append(circular)
    with pytest.raises(ValueError):
        sugar.run(dict(_spec(), steps=circular))
    high_fanout = [None]
    for _ in range(24):
        high_fanout = [high_fanout, high_fanout]
    with pytest.raises(ValueError):
        sugar.run(dict(_spec(), steps=high_fanout))


def test_round_trip_external_anchor_and_input_isolation():
    spec = _spec(_split("crystals"), {"op": "swap"})
    record = sugar.run(spec)
    original = core.encode(record)
    pin = record["verification"]["record_sha256"]
    spec["steps"].clear()
    assert record["spec"] != spec
    assert core.encode(sugar.replay(world.decode(original), expected_sha256=pin)) == original
    other = sugar.run(_spec(_split("liquid")))
    assert sugar.replay(other) == other
    with pytest.raises(ValueError, match="pin"):
        sugar.replay(other, expected_sha256=pin)


@pytest.mark.parametrize("mutate", [
    lambda r: r["result"]["frames"].pop(),
    lambda r: r["result"]["frames"][-1].update(saved=None),
    lambda r: r["result"]["frames"][-1]["saved"]["exact_mg"].update(crystals=0),
    lambda r: r["result"]["frames"][1]["active"].update(crystals_g=-0.0),
    lambda r: r["result"]["frames"][1]["active"].update(water_g=True),
    lambda r: r["verification"].update(source_sha256="0"*64),
    lambda r: r["verification"].update(empirical="VALIDATED"),
    lambda r: r["verification"].update(uncertainty=0),
    lambda r: r["spec"]["steps"][0].update(keep="crystals"),
])
def test_recomputed_hash_cannot_admit_false_history(mutate):
    record = deepcopy(sugar.run(_spec(_split("liquid"))))
    mutate(record)
    del record["verification"]["record_sha256"]
    record["verification"]["record_sha256"] = core._sha(core.encode(record))
    with pytest.raises(ValueError):
        sugar.replay(record)


def test_stale_source_refusal(monkeypatch):
    monkeypatch.setattr(sugar, "_source", lambda: "f" * 64)
    with pytest.raises(ValueError, match="source"):
        sugar.run(_spec())
