"""Counter-based search reference independent of the provider and its parser."""
import random
from collections import Counter
from hashlib import sha256

import pytest

from experiments import vitriol_provider as vp

# Literal withdrawals and deposits, deliberately independent of registry construction.
TABLE = {
    "A/R": (["A/water", "A/fumarate"], "A/R"),
    "A/R18": (["A/water18", "A/fumarate"], "A/R18"),
    "A/S": (["A/water", "A/fumarate"], "A/S"),
    "A/S18": (["A/water18", "A/fumarate"], "A/S18"),
    "A/move": (["A/water"], "B/water"),
    "A/move18": (["A/water18"], "B/water18"),
    "B/R": (["B/water", "B/fumarate"], "B/R"),
    "B/R18": (["B/water18", "B/fumarate"], "B/R18"),
    "B/S": (["B/water", "B/fumarate"], "B/S"),
    "B/S18": (["B/water18", "B/fumarate"], "B/S18"),
    "B/move": (["B/water"], "A/water"),
    "B/move18": (["B/water18"], "A/water18"),
}


def _reference(initial, final, depth, work):
    words = [[]]
    matches = [[]] if initial == final else []
    cost = 0
    for _ in range(depth):
        successors = []
        for prefix in words:
            for mark in TABLE:
                if cost == work:
                    return "INCOMPLETE", cost, matches
                cost += 1
                word = prefix + [mark]
                stock = Counter(initial)
                # Re-evaluate every word from the root, including previously
                # checked letters. Counter.subtract preserves negative counts.
                for letter in word:
                    take, give = TABLE[letter]
                    stock.subtract(take)
                    if min(stock.values()) < 0:
                        break
                    stock[give] += 1
                else:
                    successors.append(word)
                    if +stock == Counter(final):
                        matches.append(word)
        words = successors
    return "EXHAUSTED", cost, matches


def _compare(initial, final, depth, work):
    goal = {
        "schema": "vitriol-formal/1", "operation": "search", "initial": initial,
        "final": final, "depth": depth, "work": work,
    }
    reference = _reference(initial, final, depth, work)
    direct = vp.run(goal)
    assert vp.encode(vp.run(goal, indexed=True)) == vp.encode(direct)
    result = direct["result"]
    assert (result["status"], result["work"], result["routes"]) == reference
    return direct


def test_order_stats_and_all_prefixes():
    water = {"A/water": 1}
    # A single branch per level, 12 attempts at each of two levels.
    for work in range(26):
        _compare(water, water, 2, work)
    assert _compare({}, {}, 0, 0)["result"]["routes"] == [[]]
    assert _compare({}, {}, 6, 12)["result"]["status"] == "EXHAUSTED"
    assert _compare(water, water, 6, 1)["result"]["routes"] == [[]]
    assert _compare(water, water, 6, 72)["result"]["routes"][-1] == ["A/move", "B/move"] * 3


def test_opposing_histories_and_truncated_rehash():
    stocks = {"A/fumarate": 1, "B/fumarate": 1, "A/water18": 1, "B/water": 1}
    goal = {"A/S18": 1, "B/R": 1}
    complete = _compare(stocks, goal, 2, 4096)
    assert complete["result"]["routes"] == [["A/S18", "B/R"], ["B/R", "A/S18"]]
    partial = _compare(stocks, goal, 4, 91)
    assert partial["result"]["status"] == "INCOMPLETE"
    assert vp.replay(partial) == partial
    partial["result"]["status"] = "EXHAUSTED"
    payload = {k: partial[k] for k in ("request", "result")}
    partial["verification"]["record_sha256"] = sha256(vp.encode(payload)).hexdigest()
    with pytest.raises(ValueError, match="replay"):
        vp.replay(partial)


def test_spec_first_finite_cases():
    randomizer = random.Random(20261218)
    keys = [f"{site}/{name}" for name in ("fumarate", "water", "water18") for site in "AB"]
    for i in range(48):
        initial = dict(Counter(randomizer.choices(keys, k=i % 7)))
        final = (initial, {}, {"A/S18": 1, "B/water": 1}, {"A/R": 1})[i % 4]
        _compare(initial, final, i % 5, [0, 1, 11, 12, 83, 4096, 216, 4096][i % 8])
    mixed = {k: 2 for k in keys}
    _compare(mixed, mixed, 5, 4096)


def test_reuse_preserves_canonical_meter_and_just_below_budget_refusal():
    from smartchem.verification import (
        VerificationBudget,
        VerificationBudgetExceeded,
        VerificationContext,
        VerificationPolicy,
    )

    request = {
        "schema": vp.SCHEMA, "operation": "search",
        "initial": {"A/water": 2, "B/water": 2}, "final": {"A/water": 2, "B/water": 2},
        "depth": 5, "work": 4096,
    }

    def run(indexed, limit):
        budget = VerificationBudget() if limit is None else VerificationBudget(canonical_work=limit)
        context = VerificationContext(VerificationPolicy(budget=budget))
        with context.activate():
            record = vp.run(request, indexed=indexed)
        return record, context.meter.snapshot()

    direct = run(False, None)
    work = direct[1].canonical_work
    assert work > 0 and run(True, None) == direct
    for mode in (False, True):
        assert run(mode, work)[0] == direct[0]
        with pytest.raises(VerificationBudgetExceeded, match="canonical_work"):
            run(mode, work - 1)
