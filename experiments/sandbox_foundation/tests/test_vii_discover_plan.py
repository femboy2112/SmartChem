"""A second stock calculation over a hand-written finite incidence table."""

from collections import Counter
from copy import deepcopy
from itertools import product

import pytest

from experiments.vitriol import core, discover
from experiments.vitriol import discover_plan as plan

ACETATE = "vitriol-bridge/1/transfer"
DONATE = "smartchem.research/proton-transfer-v1/donate"
ACCEPT = "smartchem.research/proton-transfer-v1/accept"
DIRECT = "smartchem.research/proton-transfer-v1/direct"
RIGHT = "vitriol-formal/1/A/R"
LEFT = "vitriol-formal/1/A/S"
RULES = {
    ACETATE: (("acetic_acid", "water"), ("acetate", "hydronium")),
    DONATE: (("acid", "water"), ("lactate", "hydronium")),
    ACCEPT: (("hydronium", "bicarbonate"), ("water", "carbonic")),
    DIRECT: (("acid", "bicarbonate"), ("lactate", "carbonic")),
    RIGHT: (("fumarate", "water"), ("R",)),
    LEFT: (("fumarate", "water"), ("S",)),
    RIGHT + "18": (("fumarate", "water18"), ("R18",)),
    LEFT + "18": (("fumarate", "water18"), ("S18",)),
}


def spec(
    start="acetic_acid",
    path=((ACETATE, "hydronium"), (ACCEPT, "water"), (RIGHT, "R")),
    direction="from",
):
    return {
        "schema": "vitriol-discover-plan/1",
        "start": start,
        "direction": direction,
        "steps": [{"path": k, "next": n} for k, n in path],
    }


def reference(word):
    # Buy one initial copy whenever an input has no prior unused output.
    borrowed, kept, last = Counter(), Counter(), {}
    for i, key in enumerate(word, start=1):
        before, after = RULES[key]
        for item in before:
            if kept[item]:
                kept[item] -= 1
            else:
                borrowed[item] += 1
                last[item] = i
        kept.update(after)
    frames = [dict(borrowed)]
    for key in word:
        before, after = RULES[key]
        for item in before:
            assert borrowed[item] > 0
            borrowed[item] -= 1
        borrowed.update(after)
        frames.append(dict(+borrowed))
    assert frames[-1] == dict(+kept)
    return frames, last


def check_plan(record, word):
    result = record["result"]
    frames, why = reference(word)
    assert result["frames"] == frames
    assert result["required"] == frames[0]
    assert result["final"] == frames[-1]
    assert result["shortage_step"] == why
    assert [row["id"] for row in result["paths"]] == list(word)
    assert result["round_trip"] is True and result["model"] == "NO_MODEL"
    assert record["verification"]["empirical"] == "UNVERIFIED"


def test_shared_water_is_returned_then_reused_in_three_provider_route():
    two = spec(
        "R", [(RIGHT, "water"), (ACCEPT, "hydronium"), (ACETATE, "acetic_acid")], "into"
    )
    first, second = plan.run(spec()), plan.run(two)
    check_plan(first, [ACETATE, ACCEPT, RIGHT])
    assert core.encode(first["result"]) == core.encode(second["result"])
    assert first["result"]["required"] == {
        "acetic_acid": 1,
        "water": 1,
        "bicarbonate": 1,
        "fumarate": 1,
    }
    assert first["result"]["final"] == {"acetate": 1, "carbonic": 1, "R": 1}
    assert first["result"]["shortage_step"] == {
        "acetic_acid": 1,
        "water": 1,
        "bicarbonate": 2,
        "fumarate": 3,
    }
    pin = first["verification"]["record_sha256"]
    assert plan.replay(core.decode(core.encode(first)), expected_sha256=pin) == first
    with pytest.raises(ValueError, match="pin"):
        plan.replay(second, expected_sha256=pin)


def test_all_64_ordered_pairs_against_hand_written_incidence():
    accepted = 0
    for first, second in product(RULES, repeat=2):
        a, b = RULES[first]
        c, d = RULES[second]
        common = sorted(set(b) & set(c))
        request = spec(a[0], [(first, common[0] if common else b[0]), (second, d[0])])
        if common:
            record = plan.run(request)
            check_plan(record, [first, second])
            opposite = spec(d[0], [(second, common[0]), (first, a[0])], "into")
            assert plan.run(opposite)["result"] == record["result"]
            accepted += 1
        else:
            with pytest.raises(ValueError, match="connect"):
                plan.run(request)
    assert accepted == 6


@pytest.mark.parametrize("start", ["water", "hydronium"])
def test_eight_step_word_needs_one_initial_loan_even_with_zero_net_change(start):
    pair = [(DONATE, "hydronium"), (ACCEPT, "water")]
    steps = (pair if start == "water" else pair[::-1]) * 4
    record = plan.run(spec(start, steps))
    check_plan(record, [k for k, _ in steps])
    assert len(core.encode(record)) < core.LIMIT
    assert record["result"]["required"] == {start: 1, "acid": 4, "bicarbonate": 4}
    assert record["result"]["final"] == {start: 1, "lactate": 4, "carbonic": 4}
    with pytest.raises(ValueError):
        plan.run(spec(start, steps + [steps[0]]))


@pytest.mark.parametrize(
    "change",
    [
        {"schema": "history"},
        {"direction": "backwards"},
        {"start": ["acetic_acid"]},
        {"start": "sucrose"},
        {"steps": []},
        {"steps": "ignored"},
        {"initial": {"water": 100}},
        {"steps": [{"path": ACETATE, "next": "hydronium", "dose": 1}]},
        {"steps": [{"path": "vitriol-formal/1/B/R", "next": "R"}]},
        {"steps": [{"path": ACETATE, "next": "water"}]},
        {"steps": [{"path": ACETATE, "next": ["hydronium"]}]},
        {"steps": [{"path": [ACETATE], "next": "acetate"}]},
    ],
)
def test_no_implicit_stock_or_operations(change):
    with pytest.raises(ValueError):
        plan.run({**spec(), **change})


def test_no_unlabelled_credit_for_a_required_isotope_or_mirror():
    with pytest.raises(ValueError):
        plan.run(spec("hydronium", [(ACCEPT, "water"), (RIGHT + "18", "R18")]))
    with pytest.raises(ValueError):
        plan.run(spec("S", [(RIGHT, "fumarate")], "into"))
    check_plan(plan.run(spec("water18", [(RIGHT + "18", "R18")])), [RIGHT + "18"])


@pytest.mark.parametrize(
    "change",
    [
        lambda p: p["nodes"][0].update(compartment="B"),
        lambda p: p["nodes"][0].update(phase="liquid"),
        lambda p: p["nodes"][1].update(identity=p["nodes"][0]["identity"]),
        lambda p: p["nodes"][1]["atoms"][0].update(isotope=18),
        lambda p: p["nodes"][2]["tetrahedral"][0].__setitem__(1, 2),
        lambda p: p["nodes"][0].update(directions=[]),
        lambda p: p["required"].clear(),
        lambda p: p["final"].clear(),
    ],
)
def test_reject_changed_node_or_phase_even_if_display_ids_agree(monkeypatch, change):
    native = discover._path

    def faulty(provider, rule, cards):
        path = native(provider, rule, cards)
        if path["id"] == RIGHT:
            change(path["proof"])
        return path

    monkeypatch.setattr(discover, "_path", faulty)
    with pytest.raises(ValueError):
        plan.run(spec())


def test_inconsistent_minimum_stops_before_a_plan_is_published(monkeypatch):
    import dataclasses

    native = plan.compile_inventory_interface

    def faulty(*args, **kwargs):
        result = native(*args, **kwargs)
        too_much = tuple((material, n + 1) for material, n in result.required)
        return dataclasses.replace(result, required=too_much)

    monkeypatch.setattr(plan, "compile_inventory_interface", faulty)
    with pytest.raises(ValueError, match="minimal"):
        plan.run(spec())


def test_replay_resists_forged_and_rehashed_history(monkeypatch):
    good = plan.run(spec())
    for change in (
        lambda r: r["frames"][1].pop("hydronium"),
        lambda r: r["paths"].reverse(),
        lambda r: r["shortage_step"].clear(),
        lambda r: r["required"].update(water=True),
        lambda r: r["final"].pop("acetate"),
    ):
        bad = deepcopy(good)
        change(bad["result"])
        pins = bad["verification"]
        del pins["record_sha256"]
        pins["record_sha256"] = core._sha(core.encode(bad))
        with pytest.raises(ValueError, match="replay"):
            plan.replay(bad)
    monkeypatch.setattr(plan, "_IMPORTED", "0" * 64)
    with pytest.raises(ValueError, match="source"):
        plan.replay(good)
