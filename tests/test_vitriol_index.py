"""Independent prefix oracle and adversarial checks for finite ordered inventory searches."""
from dataclasses import asdict, replace
from itertools import product

import pytest

from experiments.principia.index import Cursor, Search, Task
from experiments.principia.quotient import (
    Machine,
    Quotient,
    RefinementBudgetExceeded,
    State,
    Step,
    minimize,
)


def _machine():
    a = Step("go", ("one",), 1, "a")
    b = Step("go", ("two",), 2, "b")
    finish = Step("go", ("hit",), 3, "yes")
    null = Step("go", ("miss",), 4, "no")
    return Machine("source", (
        State("root", (), (a, b, b, replace(b, request="ignored"))),
        State("a", ("same",), (null, null, finish)),
        State("b", ("same",), (null, null, finish)),
        State("yes", ("yes",)),
        State("no", ("no",)),
    ))


def _oracle(machine, task):
    """Explicitly expand the entire small tree, then slice the preorder visit list."""
    states = {state.key: state for state in machine.states}
    visits = []

    def expand(state, path):
        depth = len(path)
        final = depth == len(task.requests)
        visits.append(path if final and state.observation == task.goal else None)
        if not final:
            allowed = (s for s in state.steps if s.request == task.requests[depth])
            for i, step in enumerate(allowed):
                expand(states[step.target], (*path, (i, step)))

    expand(states[task.start], ())
    output = []
    for work, candidate in enumerate(visits[:task.max_work], start=1):
        if candidate is not None:
            output.append(candidate)
            if len(output) == task.max_results:
                return "RESULT_LIMIT", work, tuple(output)
    if len(visits) > task.max_work:
        return "WORK_LIMIT", task.max_work, tuple(output)
    return "EXHAUSTED", len(visits), tuple(output)


def test_all_prefixes_equal_independent_expansion_including_permutation_and_duplicate_rows():
    original = _machine()
    root, *others = original.states
    for order in (root.steps, root.steps[::-1]):
        machine = replace(original, states=(replace(root, steps=order), *others))
        proof = minimize(machine)
        assert ("a", "b") in proof.blocks
        for work, count in product(range(15), range(1, 5)):
            task = Task("root", ("go", "go"), ("yes",), work, count)
            expected = _oracle(machine, task)
            direct = Search(machine, task, indexed=False).run()
            for quotient in (None, proof):
                result = Search(machine, task, quotient=quotient).run()
                assert result == direct
                assert (result.status, result.work, result.paths) == expected
                assert result.produced == len(result.paths)
                assert result.cursor is None


def test_every_split_and_cancellation_recovers_the_exact_prefix_under_the_same_contract():
    machine = _machine()
    for work, count in ((0, 1), (3, 2), (8, 1), (11, 3), (14, 4)):
        task = Task("root", ("go", "go"), ("yes",), work, count)
        plan = Search(machine, task, quotient=minimize(machine))
        all_at_once = plan.run()
        for quantum in range(1, 15):
            page = plan.run(cancelled=lambda: True)
            assert page.status == ("CANCELLED" if work else "WORK_LIMIT")
            paths = ()
            while page.cursor:
                previous = page.cursor
                page = plan.run(quantum=quantum, resume=(Cursor(**asdict(previous)), previous.digest))
                assert 0 < page.work - previous.work <= quantum
                paths += page.paths
            assert (page.status, page.work, page.produced, paths) == (
                all_at_once.status, all_at_once.work, all_at_once.produced, all_at_once.paths,
            )


def test_resume_refuses_changed_context_and_cursor_substitution():
    machine = _machine()
    task = Task("root", ("go", "go"), ("yes",), 20, 5)
    plan = Search(machine, task)
    stop = plan.run(quantum=5).cursor
    assert (stop.work, stop.produced) == (5, 1)
    for mutation in (replace(stop, work=7), replace(stop, produced=0), replace(stop, work=True)):
        with pytest.raises(ValueError):
            plan.run(resume=(mutation, stop.digest))
    for other in (
        Search(replace(machine, source_digest="other"), task),
        Search(replace(machine, states=(replace(machine.states[0], steps=()), *machine.states[1:])), task),
        Search(machine, replace(task, goal=("no",))),
        Search(machine, replace(task, requests=("go",))),
        Search(machine, replace(task, max_work=21)),
        Search(machine, replace(task, max_results=1)),
        Search(machine, replace(task, start="b")),
    ):
        with pytest.raises(ValueError):
            other.run(resume=(stop, stop.digest))


def test_refuse_unsafe_quotient_unordered_witnesses_and_unbounded_preparation():
    machine = _machine()
    task = Task("root", ("go", "go"), ("yes",), 20, 5)
    unsafe = Quotient(machine.digest, (("root",), ("a", "b"), ("yes", "no")))
    with pytest.raises(ValueError):
        Search(machine, task, quotient=unsafe)
    with pytest.raises(ValueError):
        Search(replace(machine, ordered=False), task)
    with pytest.raises(RefinementBudgetExceeded):
        Search(machine, task, max_cells=1)
    with pytest.raises(ValueError):
        replace(task, max_work=True)
    with pytest.raises(ValueError):
        replace(task, requests=("go",) * 65)


def test_cycle_and_joint_stock_bound_to_exact_history_source():
    from experiments.principia.inventory_quotient import inventory_machine
    from experiments.principia_history import audited_routes

    cycle = Machine("cycle", (State("s", (), (Step("again", (), 0, "s"),) * 2),))
    task = Task("s", ("again",) * 30, ("absent",), 100_000, 2)
    page = Search(cycle, task).run()
    assert page.status == "WORK_LIMIT" and page.work == task.max_work and not page.paths
    source, projection, initial, _, (first, genuine, _) = audited_routes()
    machine = inventory_machine(replace(source, initial=(initial,)), projection, horizon=2)
    goal, = (s.observation for s in machine.states if s.observation[0] == "closed")
    task = Task(machine.states[0].key, (first.action, genuine.action), goal, 50, 2)
    actual = Search(machine, task, quotient=minimize(machine)).run()
    assert (actual.status, actual.work, actual.paths) == _oracle(machine, task)
    assert tuple(step.effect[0] for _, step in actual.paths[0]) == (first.mark, genuine.mark)


def test_cancel_a_resumed_null_span_without_charging_the_rest_of_it():
    machine = _machine()
    task = Task("root", ("go", "go"), ("unreachable",), 20, 5)
    plan = Search(machine, task)
    stop = plan.run(quantum=3).cursor
    cancelled = plan.run(resume=(stop, stop.digest), cancelled=lambda: True)
    assert cancelled.status == "CANCELLED" and cancelled.cursor == stop


def test_actual_targets_survive_merging_even_when_successor_keys_differ():
    machine = _machine()
    root, left, right, yes, no = machine.states
    alternate = replace(right, steps=(*right.steps[:2], replace(right.steps[2], target="other-yes")))
    machine = replace(machine, states=(root, left, alternate, yes, no, State("other-yes", yes.observation)))
    task = Task("root", ("go", "go"), ("yes",), 20, 5)
    proof = minimize(machine)
    assert ("a", "b") in proof.blocks
    page = Search(machine, task, quotient=proof).run()
    assert tuple(path[-1][1].target for path in page.paths) == ("yes", "other-yes", "other-yes")
    assert tuple(path[0][0] for path in page.paths) == (0, 1, 2)


def test_seeded_cyclic_machines_against_full_expansion_with_schedule_changes():
    from random import Random
    rng = Random(4016)
    for iteration in range(50):
        keys = ("a", "b", "c")
        states = tuple(
            State(key, (rng.choice(("no", "yes")),), tuple(
                Step(rng.choice(("x", "y")), ("effect",), rng.randrange(3), rng.choice(keys))
                for _ in range(rng.randrange(6))
            )) for key in keys
        )
        machine = Machine(f"fixture-{iteration}", states)
        requests = tuple(rng.choice(("x", "y")) for _ in range(rng.randrange(5)))
        task = Task("a", requests, ("yes",), rng.randrange(25), rng.randrange(1, 5))
        check = _oracle(machine, task)
        direct = Search(machine, task, indexed=False)
        indexed = Search(machine, task, quotient=minimize(machine))
        page = indexed.run(quantum=1)
        paths = page.paths
        while page.cursor:
            which = rng.choice((direct, indexed))
            page = which.run(quantum=rng.randrange(1, 4), resume=(page.cursor, page.cursor.digest))
            paths += page.paths
        assert (page.status, page.work, paths) == check
