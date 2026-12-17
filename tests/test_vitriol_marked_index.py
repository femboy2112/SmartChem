"""Native BFS parity, including the final charged edge of a layer with no children."""
from dataclasses import replace

import pytest

from experiments import vitriol_marked as marked
from experiments.principia.marked_index import search

START = {"acid": 1, "bicarbonate": 1, "water": 1}
GOAL = {"water": 1, "carbonic": 1, "lactate": 1}


@pytest.mark.parametrize("initial,final,depth", (
    (START, GOAL, 3), (START, GOAL, 1), (START, START, 0), ({}, GOAL, 2),
    ({"acid": 1, "bicarbonate": 1}, {"carbonic": 1, "lactate": 1}, 8),
))
def test_every_short_prefix_verifies_with_the_original_checker(initial, final, depth):
    end = marked.search(initial, final, depth=depth, work=100)
    assert end.status == "EXHAUSTED"
    for work in range(end.work + 2):
        actual = search(initial, final, depth=depth, work=work)
        assert actual == marked.search(initial, final, depth=depth, work=work)
        assert marked.verify_search(actual, initial, final, depth=depth, work=work)


def test_convergent_relay_permutations_and_mutated_final_stock():
    initial = {"acid": 8, "bicarbonate": 8, "water": 8, "hydronium": 8}
    target = {**initial, "acid": 2, "bicarbonate": 2, "carbonic": 6, "lactate": 6}
    for work in (0, 14, 1092, 3278, 6721, 9839, 9840):
        actual = search(initial, target, depth=8, work=work)
        assert actual == marked.search(initial, target, depth=8, work=work)
        assert marked.verify_search(actual, initial, target, depth=8, work=work)
    assert actual.status == "EXHAUSTED"
    assert len(actual.routes) == 1 + 42 + 420
    missing = {**target, "carbonic": 5}
    assert not search(initial, missing, depth=8, work=9840).routes
    assert not marked.verify_search(replace(actual, routes=actual.routes[::-1]),
                                    initial, target, depth=8, work=9840)


def test_invalid_budget_and_changed_ancestor_stock_cannot_share_replies():
    for work in (-1, False, 10001):
        with pytest.raises(ValueError):
            search(START, GOAL, depth=3, work=work)
    assert not search({**START, "water": 2}, GOAL, depth=3, work=100).routes
    assert search(START, GOAL, depth=3, work=100).routes == (("direct",), ("donate", "accept"))
