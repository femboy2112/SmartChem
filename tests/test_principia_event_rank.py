"""Ordinal certificates for actual event witnesses and a growing lower-rank axis."""
from dataclasses import replace

import pytest

from experiments.principia.event_rank import (
    RankDrop,
    certify_event_route_rank,
    multiset_rank_drop,
)
from smartchem.experiment.event_search import search_event_routes
from smartchem.smiles import parse_smiles


def test_generalized_rank_allows_growth_below_decreasing_coefficient():
    assert RankDrop((2, 1, 0, 3), (2, 0, 999, 999), 1).first_changed == 1
    for before, after, axis in (
        ((2, 1), (2, 1), 1),
        ((2, 1), (1, 0), 1),
        ((2, 1), (3, 0), 1),
        ((1,), (-1,), 0),
        ((1,), (0, 0), 0),
    ):
        with pytest.raises(ValueError):
            RankDrop(before, after, axis)


def test_multiset_rank_certifies_fan_out_and_rejects_a_self_supplying_obligation():
    previous = ((2, 3), (2, 3), (3, 1))
    successors = ((2, 3), (2, 2), (2, 2), (1, 99), (3, 1))
    assert multiset_rank_drop(previous, successors) == ((2, 3), 1)
    with pytest.raises(ValueError):
        multiset_rank_drop(previous, (*successors, (2, 3)))
    with pytest.raises(ValueError):
        multiset_rank_drop(previous, (*successors, (3, 1)))


@pytest.mark.parametrize(
    "target, stock, axis, budget",
    (
        ("C1=CCCC=C1", "C=CC=CC=C", 2, "lateral_hops"),
        ("O=C1CCCO1", "OCCCC(=O)O", 0, "max_coproduct_events"),
    ),
)
def test_actual_route_requires_its_event_budget(target, stock, axis, budget):
    result = search_event_routes(parse_smiles(target), reagents=(), available=(parse_smiles(stock),))
    (route,) = result.routes
    ((proof,),) = certify_event_route_rank(route, result.receipt)
    assert proof.first_changed == axis
    with pytest.raises(ValueError):
        certify_event_route_rank(route, replace(result.receipt, **{budget: 0}))


def test_identical_scission_reactants_keep_multiplicity_in_rank_witness():
    acid = parse_smiles("CC(=O)O")
    target = parse_smiles("CC(=O)OC(=O)C")
    result = search_event_routes(
        target, reagents=(parse_smiles("O"),), available=(acid,), max_depth=1,
        lateral_hops=0, max_coproduct_events=0,
    )
    (route,) = result.routes
    ((left, right),) = certify_event_route_rank(route, result.receipt)
    assert left == right
    assert left.first_changed == 1
