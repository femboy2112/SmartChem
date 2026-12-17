from dataclasses import replace
from itertools import product

import pytest

from experiments.principia.history import (
    EventKind,
    Material,
    Projection,
    ReactionEvent,
    SourceRelation,
    inventory,
)
from experiments.principia.inventory_quotient import inventory_machine
from experiments.principia.observer import (
    InconsistentEvidence,
    Observer,
    ObserverBudgetExceeded,
    Probe,
    Reading,
    Rival,
)
from experiments.principia.quotient import (
    Machine,
    Quotient,
    RefinementBudgetExceeded,
    State,
    Step,
    distinguish,
    minimize,
    verify_quotient,
)


def transition(target, *, effect="source-mark", cost=1):
    return Step("request", (effect,), cost, target)


def _valid_partitions(machine):
    """Exhaustive small-model check using block-number assignments."""
    for labels in product(range(len(machine.states)), repeat=len(machine.states)):
        index = dict(zip((state.key for state in machine.states), labels))
        checks = {}
        for state in machine.states:
            row = [(step.request, step.effect, step.cost, index[step.target]) for step in state.steps]
            signature = state.observation, tuple(row if machine.ordered else sorted(row))
            label = index[state.key]
            if label in checks and checks[label] != signature:
                break
            checks[label] = signature
        else:
            yield {frozenset(k for k, v in index.items() if v == label) for label in checks}


@pytest.mark.parametrize("ordered", [False, True])
@pytest.mark.parametrize("cost,multiplicity,swap", product((1, 2), (1, 2), (False, True)))
def test_coarsest_partition_against_exhaustive_assignments(ordered, cost, multiplicity, swap):
    first = transition("first")
    second = transition("second")
    right = [replace(first, cost=cost)] * multiplicity + [second]
    if swap:
        right.reverse()
    machine = Machine("pin", (
        State("left", ("view",), (first, second)),
        State("right", ("view",), tuple(right)),
        State("first", ("positive",)),
        State("second", ("negative",)),
    ), ordered)
    receipt = minimize(machine)
    assert verify_quotient(machine, receipt, trusted_source="pin")
    valid = list(_valid_partitions(machine))
    coarsest = min(valid, key=len)
    assert {frozenset(block) for block in receipt.blocks} == coarsest
    assert all(any(block <= coarse for coarse in coarsest) for partition in valid for block in partition)
    assert (distinguish(machine, "left", "right") is None) == any(
        {"left", "right"} <= block for block in coarsest
    )


def test_shortest_branching_depth_and_source_mutations():
    machine = Machine("original-source", (
        State("A", ("present",), (transition("C"),)),
        State("B", ("present",), (transition("D"),)),
        State("A-alias", ("present",), (transition("C"),)),
        State("C", ("present",)),
        State("D", ("present",), (transition("D"),)),
    ))
    receipt = minimize(machine)
    assert ("A", "A-alias") in receipt.blocks
    separation = distinguish(machine, "A", "B")
    assert separation.depth == 2
    assert separation.request == "request"
    assert separation.successor_block == ("A", "A-alias", "B", "D")
    assert separation.counts == (0, 1)
    assert not verify_quotient(machine, receipt, trusted_source="different-source")
    forged = Quotient(machine.digest, (("A", "B", "A-alias"), ("C",), ("D",)))
    assert not verify_quotient(machine, forged, trusted_source=machine.source_digest)
    with pytest.raises(RefinementBudgetExceeded):
        minimize(machine, max_work=5)


def test_inventory_aperture_distinguishes_joint_demands_and_keeps_harmless_aliases():
    a, b, c, product_marker = (Material(x, "declared", "vessel") for x in "abcp")
    stock_double = inventory({a: 2})
    stock_split = inventory({a: 1, b: 1})
    stock_alias = inventory({a: 1, c: 1})
    event = ReactionEvent("joined", "two-a", "v1", "control", EventKind.MODELED,
                          stock_double, inventory({product_marker: 1}))
    projection = Projection(((a, "units"), (b, "units"), (c, "units"), (product_marker, "product")))
    source = SourceRelation("finite control", "v1", "closed", (stock_double, stock_split, stock_alias), (event,))
    machine = inventory_machine(source, projection, horizon=1)
    positive, = (state for state in machine.states[:3] if state.steps)
    aliases = tuple(state for state in machine.states[:3] if not state.steps)
    assert len(aliases) == 2
    assert all(s.observation == positive.observation for s in aliases)
    receipt = minimize(machine)
    assert tuple(s.key for s in aliases) in receipt.blocks
    assert distinguish(machine, positive.key, aliases[0].key).counts == (1, 0)
    with pytest.raises(RefinementBudgetExceeded):
        inventory_machine(source, projection, horizon=1, max_states=3)
    with pytest.raises(RefinementBudgetExceeded):
        inventory_machine(source, projection, horizon=1, max_work=3)


def _read(snapshot, probe, outcome):
    reading = Reading(snapshot, probe.name, probe.source_family, outcome)
    return reading, reading.digest


def test_minimax_observer_matches_exhaustive_permutation_control():
    low = frozenset({"low"})
    high = frozenset({"high"})
    probes = (
        Probe("constitution", 1, ("low", "high"), "graph"),
        Probe("marked bond", 3, ("low", "high"), "raw bond"),
        Probe("isotope", 4, ("low", "high"), "isotope rail"),
        Probe("joint", 6, ("a", "b", "c"), "full graph"),
    )
    rivals = (
        Rival("one", "first", (low, low, low, frozenset({"a"}))),
        Rival("two", "second", (low, high, low, frozenset({"b"}))),
        Rival("three", "third", (high, low, high, frozenset({"c"}))),
    )
    observer = Observer("paired snapshot", probes, rivals)

    def exhaustive_cost(active, remaining):
        if len({r.task for r in active}) == 1:
            return 0
        choices = []
        for i in remaining:
            children = [
                [r for r in active if outcome in r.predictions[i]]
                for outcome in probes[i].outcomes
            ]
            options = [exhaustive_cost(child, remaining - {i}) for child in children if child]
            choices.append(probes[i].cost + max(options))
        return min(choices, default=float("inf"))

    plan = observer.plan()
    assert plan.cost == exhaustive_cost(rivals, set(range(len(probes)))) == 4
    assert plan.probe == "constitution"
    assert dict(plan.branches)["high"].task == "third"
    assert dict(plan.branches)["low"].probe == "marked bond"
    evidence = (_read(observer.snapshot, probes[0], "low"),)
    assert observer.plan(evidence).cost == 3
    with pytest.raises(ObserverBudgetExceeded):
        observer.plan(max_beliefs=1)


def test_unknown_does_not_equal_absent_and_shared_provenance_is_not_independent_evidence():
    probe = Probe("configuration", 2, ("absent", "left", "right"), "snapshot graph")
    exact = Rival("specified", "A", (frozenset({"left"}),))
    absent = Rival("no center", "B", (frozenset({"absent"}),))
    unknown = Rival("unperceived", "C", (None,))
    observer = Observer("sample A", (probe,), (exact, absent, unknown))
    assert observer.plan() is None
    assert observer.ambiguities()[0].common_outcomes == (("configuration", ("left",)),)
    reading, pin = _read(observer.snapshot, probe, "absent")
    assert observer.survivors(((reading, pin), (reading, pin))) == (absent, unknown)
    with pytest.raises(InconsistentEvidence):
        observer.survivors(((reading, pin), _read(observer.snapshot, probe, "right")))
    for mutation in (
        replace(reading, snapshot="sample B"),
        replace(reading, source_family="unpaired witness"),
        replace(reading, outcome="right"),
    ):
        with pytest.raises(ValueError):
            observer.survivors(((mutation, pin),))
    with pytest.raises(InconsistentEvidence):
        replace(observer, rivals=(exact, absent)).survivors((_read(observer.snapshot, probe, "right"),))


def test_same_word_counts_can_differ_in_branching_information():
    yes = State("yes", ("open",))
    p = Step("b", (), 0, "yes")
    q = Step("c", (), 0, "yes")
    machine = Machine("finite trace countermodel", (
        State("A", ("open",), (transition("both"), transition("neither"))),
        State("B", ("open",), (transition("b-only"), transition("c-only"))),
        State("both", ("open",), (p, q)),
        State("neither", ("open",)),
        State("b-only", ("open",), (p,)),
        State("c-only", ("open",), (q,)),
        yes,
    ), ordered=False)
    states = {state.key: state for state in machine.states}

    def count_word(key, word):
        if not word:
            return 1
        return sum(count_word(step.target, word[1:]) for step in states[key].steps if step.request == word[0])

    for depth in range(4):
        for word in product(("request", "b", "c"), repeat=depth):
            assert count_word("A", word) == count_word("B", word)
    assert distinguish(machine, "A", "B").depth == 2


def test_integrated_probe_with_actual_recognizers_and_marked_configuration():
    from experiments.principia_observer import run_probe

    receipt = run_probe()
    assert receipt["inventory"]["separator"]["depth"] == 1
    assert receipt["capsule"]["expanded_positions"] == 8
    assert receipt["capsule"]["retained_nodes"] == 5
    assert receipt["observer"]["minimum_worst_cost"] == 2
    assert len(receipt["observer"]["missing_distinctions_with_unmarked_configuration"]) == 2


def test_nontext_task_alias_cannot_create_a_false_zero_cost_decision():
    with pytest.raises(ValueError):
        Observer("snapshot", (), (Rival("A", True, ()), Rival("B", 1, ())))


def test_ambiguity_witness_budget_refuses_before_quadratic_expansion():
    observer = Observer("snapshot", (), tuple(Rival(x, x, ()) for x in "abc"))
    with pytest.raises(ObserverBudgetExceeded):
        observer.ambiguities(max_work=2)
    assert len(observer.ambiguities(max_work=3)) == 3


def test_one_shot_evidence_cannot_reintroduce_excluded_outcomes():
    observer = Observer("snapshot", (Probe("p", 1, ("a", "b"), "family"),), (
        Rival("left", "first", (None,)), Rival("right", "second", (None,)),
    ))
    pair = _read(observer.snapshot, observer.probes[0], "a")
    witness, = observer.ambiguities((pair,))
    assert witness.common_outcomes == (("p", ("a",)),)
    # A one-shot iterable was exhausted by the first pass through survivors.
    # The ambiguity witness then offered 'b' as if 'a' had never been observed.
    for evidence in (iter((pair,)), (iter(pair),)):
        with pytest.raises(ValueError, match="tuple"):
            observer.ambiguities(evidence)
