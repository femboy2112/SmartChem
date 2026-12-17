"""Fresh, warm, mutated and work-budget controls for literal event enumeration reuse."""
from __future__ import annotations


import pytest

from experiments.principia_event_cache import literal
from smartchem.category import Bond, Molecule
from smartchem.experiment.event_cache import EventExpansionCache
from smartchem.experiment.event_search import search_event_routes
from smartchem.smiles import parse_smiles
from smartchem.transform_provider import CappedScissionProvider, TransformProviderRegistry
from smartchem.verification import (
    EnumerationCache,
    VerificationBudget,
    VerificationBudgetExceeded,
    VerificationContext,
    VerificationPolicy,
    charge_canonical_work,
    work_transparent_cache,
)


RING = parse_smiles("C1=CCCC=C1")
OPEN = parse_smiles("C=CC=CC=C")


def _run(target=RING, *, stock=(OPEN,), budget=None, **kwargs):
    context = VerificationContext(
        VerificationPolicy(budget=budget if budget is not None else VerificationBudget.unlimited())
    )
    with context.activate():
        result = search_event_routes(target, reagents=(), available=stock, **kwargs)
    return literal(result), context.meter.snapshot()


def test_warm_fresh_and_disabled_preserve_full_routes_and_verifier_work():
    reference = _run()
    assert reference[1].canonical_work > 0
    cache = EventExpansionCache()
    assert _run(expansion_cache=cache) == reference
    assert _run(expansion_cache=cache) == reference
    assert cache.stats().hits > 0
    disabled = EventExpansionCache(enabled=False)
    assert _run(expansion_cache=disabled) == reference
    assert disabled.stats().entries == 0
    threshold = VerificationBudget(canonical_work=reference[1].canonical_work - 1)
    for candidate in (None, cache, disabled, EventExpansionCache()):
        with pytest.raises(VerificationBudgetExceeded, match="canonical_work"):
            _run(expansion_cache=candidate, budget=threshold)


def test_a_warm_entry_cannot_hide_budget_and_stock_distinctions():
    cache = EventExpansionCache()
    search_event_routes(RING, reagents=(), available=(OPEN,), expansion_cache=cache)
    starved = dict(lateral_match_budget=1)
    assert _run(expansion_cache=cache, **starved) == _run(**starved)
    starved_result = search_event_routes(RING, reagents=(), expansion_cache=cache, **starved)
    assert starved_result.receipt.lateral_match_truncated > 0
    assert not starved_result.receipt.complete
    before = cache.stats().hits
    assert _run(stock=(), expansion_cache=cache) == _run(stock=())
    assert cache.stats().hits > before


def test_raw_molecule_presentation_is_retained_in_the_key():
    n = len(RING.atoms)
    reversed_ring = Molecule(
        tuple(reversed(RING.atoms)),
        frozenset(Bond(n - 1 - bond.j, n - 1 - bond.i, bond.order) for bond in RING.bonds),
    )
    assert reversed_ring != RING and reversed_ring.canonical() == RING.canonical()
    cache = EventExpansionCache()
    _run(expansion_cache=cache)
    before = cache.stats()
    reversed_result = _run(target=reversed_ring, expansion_cache=cache)
    assert reversed_result == _run(target=reversed_ring)
    assert cache.stats().hits == before.hits
    assert cache.stats().misses > before.misses


def test_custom_registry_with_same_manifest_does_not_consume_a_cached_expansion():
    class PartialProvider(CappedScissionProvider):
        def enumerate_transforms(self, reactant, reagents, *, budget):
            return (), False

    registry = TransformProviderRegistry((PartialProvider(),))
    target = parse_smiles("CC(=O)OC(=O)C")
    options = dict(
        reagents=(parse_smiles("O"),), max_depth=1, lateral_hops=0, max_coproduct_events=0,
    )
    cache = EventExpansionCache()
    exhaustive = search_event_routes(target, expansion_cache=cache, **options)
    before = cache.stats()
    partial = search_event_routes(target, registry=registry, expansion_cache=cache, **options)
    assert partial.receipt.transform_grammar_digest == exhaustive.receipt.transform_grammar_digest
    assert partial.receipt.incomplete_expansions and not partial.receipt.complete
    assert cache.stats() == before


def test_oversize_work_closure_is_returned_without_retention():
    cache = EnumerationCache(max_entry_work_nodes=2)

    @work_transparent_cache(maxsize=4)
    def canonical_work(value):
        charge_canonical_work(1)
        return value

    def compute():
        return (canonical_work(1), canonical_work(2)), False

    assert cache.get_or_compute("candidate", compute) == ((1, 2), False)
    assert cache.stats().entries == 0
