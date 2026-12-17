"""A finite future-test aperture over SmartChem's marked inventory relation."""
from __future__ import annotations

import json
from collections import deque

from smartchem.contracts import canonical_digest

from .history import EventKind, Inventory, Projection, SourceRelation, forward_incidence
from .quotient import Machine, RefinementBudgetExceeded, State, Step


def inventory_machine(
    source: SourceRelation,
    projection: Projection,
    *,
    horizon: int,
    kinds: frozenset[EventKind] = frozenset({EventKind.MODELED}),
    max_states: int = 4_096,
    max_work: int = 100_000,
) -> Machine:
    """Materialize only reachable whole inventories within a declared horizon.

    Report effects retain the literal ordered source marks. Cost is unit cost
    per modeled event. The aperture counter charges touched inventory entries.
    """
    if type(horizon) is not int or horizon < 0:
        raise ValueError("the aperture horizon must be a nonnegative integer")
    if any(type(limit) is not int or limit <= 0 for limit in (max_states, max_work)):
        raise ValueError("aperture budgets must be positive integers")
    if type(kinds) is not frozenset or not kinds or any(type(k) is not EventKind for k in kinds):
        raise ValueError("event kinds must be declared")
    if {material for material, _ in projection.slots} != source.materials:
        raise ValueError("the projection must cover the declared material coordinates")
    if not source.initial:
        raise ValueError("a quotient aperture needs at least one initial inventory")
    if len(source.initial) > max_states or len(source.events) > max_work:
        raise RefinementBudgetExceeded("initial inventory or event scan exceeds the aperture budget")

    agenda: deque[tuple[int, Inventory]] = deque()
    keys: dict[tuple[int, Inventory], str] = {}
    states = []
    remaining = max_work - len(source.events)
    events = tuple(event for event in source.events if event.kind in kinds)
    effects = {
        event.mark: (event.mark, event.rule_version, event.provenance, event.kind.value)
        for event in events
    }

    def admit(node: tuple[int, Inventory]) -> str:
        if node not in keys:
            if len(keys) == max_states:
                raise RefinementBudgetExceeded("inventory states exceed the aperture budget")
            keys[node] = f"inventory-{len(keys)}"
            agenda.append(node)
        return keys[node]

    for stock in source.initial:
        admit((horizon, stock))
    while agenda:
        node = agenda.popleft()
        steps_left, stock = node
        remaining -= 1 + len(stock)
        if remaining < 0:
            raise RefinementBudgetExceeded("inventory scan exceeds the aperture budget")
        observation = (
            "closed" if steps_left == 0 else "open",
            json.dumps(projection.observe(stock), separators=(",", ":")),
        )
        outcomes = []
        if steps_left:
            for event in events:
                remaining -= 1 + len(stock) + len(event.inputs) + len(event.outputs)
                if remaining < 0:
                    raise RefinementBudgetExceeded("event scan exceeds the aperture budget")
                after = forward_incidence(event, stock)
                if after is not None:
                    target = admit((steps_left - 1, after))
                    outcomes.append(Step(event.action, effects[event.mark], 1, target))
        states.append(State(keys[node], observation, tuple(outcomes)))
    binding = canonical_digest((
        "smartchem.research.inventory-aperture.v1", source.digest,
        projection, horizon, kinds,
    ))
    return Machine(binding, tuple(states))
