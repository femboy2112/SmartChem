"""Composition and independent sequential replay of source-bound prefix demand."""
from itertools import product

import pytest

from experiments.principia.history import (
    EventKind,
    Material,
    ReactionEvent,
    SourceRelation,
    inventory,
)
from experiments.principia.history_interface import compile_inventory_interface

A = Material("A", "liquid", "vessel")
B = Material("B", "liquid", "vessel")
C = Material("A", "liquid", "other-vessel")
EVENTS = (
    ReactionEvent("a", "convert", "v1", "synthetic", EventKind.MODELED, inventory({A: 2}), inventory({B: 1})),
    ReactionEvent("b", "transport", "v1", "synthetic", EventKind.MODELED, inventory({B: 1}), inventory({C: 1})),
    ReactionEvent("c", "use", "v1", "synthetic", EventKind.MODELED, inventory({C: 1}), inventory({C: 1})),
)
SOURCE = SourceRelation("controls", "v1", "closed", (), EVENTS)


def compile_marks(*marks, **options):
    return compile_inventory_interface(SOURCE, marks, trusted_source_digest=SOURCE.digest, **options)


def direct_replay(stock, marks):
    counts = dict(stock)
    for mark in marks:
        event = next(event for event in EVENTS if event.mark == mark)
        for material, count in event.inputs:
            old = counts.get(material, 0)
            if old < count:
                return None
            counts[material] = old - count
        for material, count in event.outputs:
            counts[material] = counts.get(material, 0) + count
    return inventory({material: count for material, count in counts.items() if count})


def test_composition_matches_sequential_replay_on_all_bounded_stock_vectors():
    a, b, c = (compile_marks(mark) for mark in ("a", "b", "c"))
    abc = a.then(b).then(c)
    assert abc == a.then(b.then(c)) == compile_marks("a", "b", "c")
    assert compile_marks().then(abc) == abc.then(compile_marks()) == abc
    assert c.change == () and c.required == inventory({C: 1})
    for marks in (("a", "b", "c"), ("b", "a", "c"), ("c", "a"), ("c",)):
        interface = compile_marks(*marks)
        for stock in product(range(4), repeat=3):
            counts = inventory({material: count for material, count in zip((A, B, C), stock) if count})
            assert interface.apply(counts) == direct_replay(counts, marks)


def test_interface_rejects_wrong_source_role_or_event_bound():
    other = SourceRelation("controls", "v1", "open", (), EVENTS)
    b = compile_inventory_interface(other, ("b",), trusted_source_digest=other.digest)
    with pytest.raises(ValueError, match="same source"):
        compile_marks("a").then(b)
    with pytest.raises(ValueError, match="pinned source"):
        compile_inventory_interface(other, ("b",), trusted_source_digest=SOURCE.digest)
    with pytest.raises(ValueError, match="event kind"):
        compile_marks("a", kinds=frozenset({EventKind.REALIZED}))
    with pytest.raises(ValueError, match="event-kind policy"):
        compile_marks("a").then(compile_marks(kinds=frozenset({EventKind.REALIZED})))
    with pytest.raises(ValueError, match="event limit"):
        compile_marks("a", "b", event_limit=1)
