"""Source-bound histories with canonical material multisets, including audited SmartChem steps."""
from collections import Counter
from dataclasses import replace
from itertools import product

import pytest

from experiments.principia_history import audited_routes
from experiments.principia.history import (
    CutCertificate,
    EventKind,
    HistoryBudget,
    HistoryRequest,
    LiftCertificate,
    LiftStatus,
    Material,
    Projection,
    ReactionEvent,
    SourceRelation,
    VerificationStatus,
    forward_incidence,
    inventory,
    lift_history,
    reciprocal_incidence,
    verify_history,
)


ACCEPT = VerificationStatus.VALID
REJECT = VerificationStatus.INVALID


def _stock(*materials):
    return inventory(Counter(materials))


def _event(mark, action, reactants, products, kind=EventKind.MODELED):
    return ReactionEvent(mark, action, "synthetic-rules-v1", "synthetic-fixture-v1", kind,
                         _stock(*reactants), _stock(*products))


def _verify(source, projection, request, certificate, **options):
    options.setdefault("trusted_source_digest", source.digest)
    return verify_history(source, projection, request, certificate, **options)


def test_real_recognizer_results_can_agree_locally_and_fail_to_glue():
    source, projection, initial, intermediate, (first, genuine, alias) = audited_routes()
    assert first.action.startswith("Diels-Alder") and genuine.action.startswith("hydrogenation")
    assert genuine.action == alias.action
    assert intermediate != alias.inputs
    common = projection.observe(intermediate)
    assert common == projection.observe(alias.inputs)
    start = projection.observe(initial)
    genuine_end = projection.observe(genuine.outputs)
    alien_end = projection.observe(alias.outputs)
    actions = (first.action, alias.action)

    for report_a, action, report_b in ((start, first.action, common), (common, alias.action, alien_end)):
        local = HistoryRequest((report_a, report_b), (action,))
        assert lift_history(source, projection, local).status is LiftStatus.LIFTED

    lawful = HistoryRequest((start, common, genuine_end), actions)
    result = lift_history(source, projection, lawful)
    assert result.status is LiftStatus.LIFTED
    assert result.certificate.marks == (first.mark, genuine.mark)
    assert result.certificate.inventories == (initial, intermediate, genuine.outputs)
    assert _verify(source, projection, lawful, result.certificate) is ACCEPT

    spurious = HistoryRequest((start, common, alien_end), actions)
    result = lift_history(source, projection, spurious)
    assert result.status is LiftStatus.IMPOSSIBLE
    assert tuple(map(len, result.certificate.layers)) == (1, 1, 0)
    assert _verify(source, projection, spurious, result.certificate) is ACCEPT


def test_source_aperture_and_private_witness_mutations_fail_independent_replay():
    source, projection, initial, intermediate, (first, genuine, alias) = audited_routes()
    reports = tuple(projection.observe(stock) for stock in (initial, intermediate, genuine.outputs))
    request = HistoryRequest(reports, (first.action, genuine.action))
    certificate = lift_history(source, projection, request).certificate
    assert isinstance(certificate, LiftCertificate)
    for mutation in (
        replace(certificate, marks=(first.mark, alias.mark)),
        replace(certificate, inventories=(initial, alias.inputs, genuine.outputs)),
        replace(certificate, marks=(first.mark, "fabricated-mark")),
    ):
        assert _verify(source, projection, request, mutation) is REJECT
    assert _verify(source, projection, request, certificate, trusted_source_digest="copied-source-name") is REJECT

    for changed_source in (
        replace(source, source="foreign-source"),
        replace(source, version="2"),
        replace(source, boundary="different compartment model"),
        replace(source, events=(first, replace(genuine, provenance="forged"), alias)),
        replace(source, events=(first, replace(genuine, rule_version="different-rules"), alias)),
    ):
        assert changed_source.digest != source.digest
        assert _verify(changed_source, projection, request, certificate) is REJECT
    reordered = replace(source, initial=tuple(reversed(source.initial)), events=tuple(reversed(source.events)))
    assert reordered.digest == source.digest

    alien_request = HistoryRequest(reports[:2] + (projection.observe(alias.outputs),), request.actions)
    cut = lift_history(source, projection, alien_request).certificate
    assert isinstance(cut, CutCertificate)
    assert _verify(source, projection, alien_request, replace(cut, layers=cut.layers[:2])) is REJECT
    assert _verify(source, projection, alien_request, replace(cut, layers=(cut.layers[0], frozenset()))) is REJECT
    assert _verify(source, projection, request, cut) is REJECT
    changed_projection = Projection(tuple((material, "new-label") for material in source.materials))
    assert _verify(source, changed_projection, alien_request, cut) is REJECT


def test_joint_inventory_multiplicity_coproduct_and_reciprocal_marks():
    feed = Material("feed", "aqueous", "source")
    alien = Material("feed", "aqueous", "elsewhere")
    main = Material("main", "aqueous", "source")
    waste = Material("coproduct", "gas", "source")
    event = _event("a", "split", (feed, feed), (main, waste))
    duplicate = replace(event, mark="b")
    initial = _stock(feed, feed, alien)
    result_stock = _stock(alien, main, waste)
    # A second mark with identical endpoints is a separate reciprocal incidence.
    assert [(edge.mark, reciprocal_incidence(edge, result_stock)) for edge in (event, duplicate)] == [
        ("a", initial), ("b", initial),
    ]
    assert forward_incidence(event, initial) == result_stock
    assert forward_incidence(event, _stock(feed, alien, alien)) is None
    assert reciprocal_incidence(event, _stock(main)) is None
    assert forward_incidence(_event("same", "carry", (feed, feed), (feed, feed)), _stock(feed)) is None

    source = SourceRelation("inventory", "1", "closed", (initial,), (duplicate, event))
    projection = Projection(tuple((material, material.identity) for material in source.materials))
    legal = HistoryRequest((projection.observe(initial), projection.observe(result_stock)), ("split",))
    result = lift_history(source, projection, legal)
    assert result.status is LiftStatus.LIFTED
    assert result.certificate.marks == (event.mark,)
    assert _verify(source, projection, legal, replace(result.certificate, marks=(duplicate.mark,))) is ACCEPT

    missing_waste = HistoryRequest((legal.reports[0], projection.observe(_stock(alien, main))), legal.actions)
    cut = lift_history(source, projection, missing_waste)
    assert cut.status is LiftStatus.IMPOSSIBLE
    assert _verify(source, projection, missing_waste, cut.certificate) is ACCEPT
    for budget in (HistoryBudget(work=1), HistoryBudget(states=1)):
        result = lift_history(source, projection, legal, budget=budget)
        assert result.status is LiftStatus.UNRESOLVED and result.certificate is None
        assert _verify(source, projection, missing_waste, cut.certificate, budget=HistoryBudget(work=1)) is (
            VerificationStatus.UNRESOLVED
        )


def test_event_realization_and_empty_initial_support_are_explicit():
    initial = _stock()
    product_lot = Material("product", "aqueous", "source")
    event = _event("predicted", "feed", (), (product_lot,))
    source = SourceRelation("boundary-ledger", "1", "explicit source event", (initial,), (event,))
    projection = Projection(((product_lot, "product"),))
    modeled = HistoryRequest(((), (("product", 1),)), ("feed",))
    assert lift_history(source, projection, modeled).status is LiftStatus.LIFTED
    realized = replace(modeled, kinds=frozenset({EventKind.REALIZED}))
    cut = lift_history(source, projection, realized)
    assert cut.status is LiftStatus.IMPOSSIBLE
    assert _verify(source, projection, realized, cut.certificate) is ACCEPT
    null = HistoryRequest(((),), ())
    assert _verify(source, projection, null, lift_history(source, projection, null).certificate) is ACCEPT
    missing = replace(modeled, reports=((("product", 1),), (("product", 1),)))
    cut = lift_history(source, projection, missing)
    assert cut.certificate.layers == (frozenset(),)
    assert _verify(source, projection, missing, cut.certificate) is ACCEPT
    with pytest.raises(ValueError, match="projection"):
        lift_history(source, Projection(()), null)


def test_inductively_closed_overapproximation_is_a_valid_cut():
    start, made, alias = (Material(label, "solid", "virtual") for label in ("start", "made", "alias"))
    edge = _event("make", "make", (start,), (made,))
    source = SourceRelation("cut", "1", "virtual", (_stock(start), _stock(alias)), (edge,))
    projection = Projection(((start, "start"), (made, "middle"), (alias, "middle")))
    request = HistoryRequest(((("start", 1),), (("middle", 1),), ()), ("make", "absent"))
    cut = lift_history(source, projection, request).certificate
    assert isinstance(cut, CutCertificate)
    closure = replace(cut, layers=(cut.layers[0], cut.layers[1] | {_stock(alias)}, frozenset()))
    assert _verify(source, projection, request, closure) is ACCEPT
    missing_real_successor = replace(closure, layers=(cut.layers[0], frozenset({_stock(alias)}), frozenset()))
    assert _verify(source, projection, request, missing_real_successor) is REJECT


def _brute_exists(source, projection, request):
    """Enumerate mark words, replay individual tokens, and observe without the lifter or checker."""
    mapping = dict(projection.slots)

    def elements(stock):
        return [material for material, count in stock for _ in range(count)]

    def report(tokens):
        return tuple(sorted(Counter(mapping[token] for token in tokens).items()))

    for start, sequence in product(source.initial, product(source.events, repeat=len(request.actions))):
        tokens = elements(start)
        if report(tokens) != request.reports[0]:
            continue
        for index, event in enumerate(sequence):
            if event.action != request.actions[index] or event.kind not in request.kinds:
                break
            try:
                for consumed in elements(event.inputs):
                    tokens.remove(consumed)
            except ValueError:
                break
            tokens.extend(elements(event.outputs))
            if report(tokens) != request.reports[index + 1]:
                break
        else:
            return True
    return False


def test_exhaustive_finite_holdout_including_shared_inventory_and_hidden_fibers():
    x, y, z = (Material(label, "solid", "virtual") for label in "xyz")
    events = (
        _event("xy", "convert", (x,), (y,)),
        _event("yx", "convert", (y,), (x,)),
        _event("joint", "join", (x, y), (z,)),
        _event("single", "join", (x, x), (z,), EventKind.COUNTERFACTUAL),
    )
    source = SourceRelation("holdout", "1", "virtual closed stock", (_stock(x, x), _stock(y, y)), events)
    projection = Projection(((x, "feed"), (y, "feed"), (z, "joined")))
    reports = ((), (("feed", 1),), (("feed", 2),), (("joined", 1),))
    for depth in range(3):
        for schedule in product(("join", "convert"), repeat=depth):
            for outputs in product(reports, repeat=depth + 1):
                request = HistoryRequest(outputs, schedule)
                result = lift_history(source, projection, request)
                expected = LiftStatus.LIFTED if _brute_exists(source, projection, request) else LiftStatus.IMPOSSIBLE
                assert result.status is expected
                assert _verify(source, projection, request, result.certificate) is ACCEPT
