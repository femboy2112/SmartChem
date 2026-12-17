"""Ordinal termination certificates for finite-arity search ranks."""
from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
from typing import TYPE_CHECKING

from smartchem.experiment.event_search import EventType, classify_event

if TYPE_CHECKING:
    from smartchem.experiment.event_search import EventRouteSearchReceipt
    from smartchem.experiment.step import ExperimentRoute


@dataclass(frozen=True)
class RankDrop:
    """A strict drop at a declared first differing coefficient.

    A tuple of n natural numbers represents coefficients of ω^(n-1), …, ω^0.
    Later coefficients may grow when an earlier coefficient drops.
    """

    before: tuple[int, ...]
    after: tuple[int, ...]
    first_changed: int

    def __post_init__(self) -> None:
        if type(self.before) is not tuple or type(self.after) is not tuple or not self.before:
            raise ValueError("ordinal rank vectors must be nonempty tuples")
        if len(self.before) != len(self.after):
            raise ValueError("ordinal rank vectors must have the same positive dimension")
        if any(type(value) is not int or value < 0 for vector in (self.before, self.after) for value in vector):
            raise ValueError("ordinal rank coefficients must be natural numbers")
        axis = self.first_changed
        if type(axis) is not int or not 0 <= axis < len(self.before):
            raise ValueError("first_changed must name a coefficient")
        if self.before[:axis] != self.after[:axis] or self.after[axis] >= self.before[axis]:
            raise ValueError("the declared first changing coefficient must strictly decrease")


def multiset_rank_drop(
    before: tuple[tuple[int, ...], ...], after: tuple[tuple[int, ...], ...]
) -> tuple[tuple[int, ...], int]:
    """Return the highest changed obligation rank and its decrease in multiplicity."""
    if type(before) is not tuple or type(after) is not tuple or not before:
        raise ValueError("an obligation drop needs a nonempty tuple of previous ranks and a tuple of new ranks")
    if not all(type(rank) is tuple and rank for rank in (*before, *after)):
        raise ValueError("obligation ranks must be nonempty tuples")
    dimension = len(before[0])
    for rank in (*before, *after):
        if len(rank) != dimension or any(type(value) is not int or value < 0 for value in rank):
            raise ValueError("obligation ranks must be equal-length vectors of natural numbers")
    multiplicity_change = Counter(before)
    multiplicity_change.subtract(after)
    changed = max((rank for rank, change in multiplicity_change.items() if change), default=None)
    if changed is None or multiplicity_change[changed] < 0:
        raise ValueError("the highest changed obligation rank must decrease in multiplicity")
    return changed, multiplicity_change[changed]


def certify_event_route_rank(
    route: ExperimentRoute, receipt: EventRouteSearchReceipt
) -> tuple[tuple[RankDrop, ...], ...]:
    """Check each displayed route step's typed rank drops in retrosynthetic order.

    Reactant multiplicity is retained. Remaining event budgets follow the path
    from the final target; each step consumes one depth allowance.
    """
    if len(route.steps) > receipt.max_depth:
        raise ValueError("route exceeds the declared depth")
    coproducts, hops = receipt.max_coproduct_events, receipt.lateral_hops
    certificates = []
    for step in reversed(route.steps):
        event = classify_event(step)
        before = (coproducts, len(step.target.atoms), hops)
        if event is EventType.INTRAMOLECULAR_COPRODUCT:
            coproducts -= 1
            axis = 0
        elif event is EventType.SCISSION:
            axis = 1
        else:
            hops -= 1
            axis = 2
        certificates.append(tuple(
            RankDrop(before, (coproducts, len(precursor.atoms), hops), axis)
            for precursor in step.reactants
        ))
    return tuple(certificates)
