from dataclasses import replace

import pytest

from smartchem.research.history import EventKind, HistoryRequest, Material, Projection, ReactionEvent, SourceRelation
from smartchem.research.history import lift_history
from smartchem.research.history_capsule import CapsuleBudgetExceeded, pack_lifts, unpack_lifts


def _two_histories():
    a, b, c, d = (((Material(x, "solid", "box"), 1),) for x in "abcd")
    edges = tuple(
        ReactionEvent(mark, mark, "fixture", "source", EventKind.MODELED, before, after)
        for mark, before, after in (("a-b", a, b), ("c-b", c, b), ("b-d", b, d))
    )
    source = SourceRelation("fixture", "1", "closed", (a, c), edges)
    projection = Projection(tuple((stock[0][0], stock[0][0].identity) for stock in (a, b, c, d)))
    left, right = (
        HistoryRequest(tuple(map(projection.observe, (start, b, d))), (action, "b-d"))
        for start, action in ((a, "a-b"), (c, "c-b"))
    )
    requests = (left, right, left)
    certificates = tuple(lift_history(source, projection, request).certificate for request in requests)
    return source, projection, requests, certificates


def test_literal_suffix_sharing_preserves_order_and_duplicate_witnesses():
    source, projection, requests, certificates = _two_histories()
    pin = {"trusted_source_digest": source.digest}
    capsule = pack_lifts(source, projection, requests, certificates, **pin)
    assert len(capsule.nodes) == 4  # Nine positions, two distinct roots and one shared suffix.
    assert capsule.routes[0] == capsule.routes[2] != capsule.routes[1]
    assert unpack_lifts(source, projection, requests, capsule, **pin) == certificates
    with pytest.raises(CapsuleBudgetExceeded):
        unpack_lifts(source, projection, requests, capsule, position_limit=8, **pin)
    with pytest.raises(CapsuleBudgetExceeded):
        pack_lifts(source, projection, requests, certificates, position_limit=8, **pin)


def test_capsule_replay_refuses_mutated_stock_mark_root_order_and_cycle():
    source, projection, requests, certificates = _two_histories()
    pin = {"trusted_source_digest": source.digest}
    capsule = pack_lifts(source, projection, requests, certificates, **pin)
    changed_mark = replace(capsule.nodes[1], mark="a-b")
    changed_stock = replace(capsule.nodes[1], stock=())
    cycle = replace(capsule.nodes[1], successor=1)
    for mutant in (changed_mark, changed_stock, cycle):
        with pytest.raises(ValueError):
            unpack_lifts(source, projection, requests, replace(
                capsule, nodes=(capsule.nodes[0], mutant, *capsule.nodes[2:])
            ), **pin)
    with pytest.raises(ValueError):
        unpack_lifts(source, projection, (requests[1], requests[0], requests[2]), capsule, **pin)
    with pytest.raises(ValueError):
        unpack_lifts(replace(source, boundary="changed"), projection, requests, capsule, **pin)
