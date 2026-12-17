"""Research-only lifts of projected chemical histories over a pinned source relation."""
from __future__ import annotations

from collections import Counter, defaultdict
from collections.abc import Callable, Mapping
from dataclasses import dataclass, field
from enum import Enum
from itertools import pairwise
from types import MappingProxyType
from typing import TYPE_CHECKING

from smartchem.contracts import canonical_digest

if TYPE_CHECKING:
    from smartchem.category import Molecule
    from smartchem.experiment.step import ExperimentStep


@dataclass(frozen=True, order=True)
class Material:
    identity: str
    phase: str
    compartment: str

    def __post_init__(self) -> None:
        _require_labels(self.identity, self.phase, self.compartment)


Inventory = tuple[tuple[Material, int], ...]
Report = tuple[tuple[str, int], ...]


def _require_labels(*values: str) -> None:
    if any(type(value) is not str or not value for value in values):
        raise ValueError("A nonempty label is required for each declared coordinate")


def _canonical_multiset(value: tuple, key_type: type) -> bool:
    return (
        type(value) is tuple
        and all(
            type(item) is tuple and len(item) == 2
            and type(item[0]) is key_type and item[0] != ""
            and type(item[1]) is int and item[1] > 0
            for item in value
        )
        and all(left[0] < right[0] for left, right in pairwise(value))
    )


def inventory(counts: Mapping[Material, int]) -> Inventory:
    """Make a canonical inventory from explicitly positive integer counts."""
    items = tuple(sorted(counts.items()))
    if not _canonical_multiset(items, Material):
        raise ValueError("Inventory requires positive exact counts on distinct material coordinates")
    return items


class EventKind(str, Enum):
    PROPOSED = "proposed"
    MODELED = "modeled"
    REALIZED = "realized"
    COUNTERFACTUAL = "counterfactual"


@dataclass(frozen=True)
class ReactionEvent:
    mark: str
    action: str
    rule_version: str
    provenance: str
    kind: EventKind
    inputs: Inventory
    outputs: Inventory

    def __post_init__(self) -> None:
        _require_labels(self.mark, self.action, self.rule_version, self.provenance)
        if type(self.kind) is not EventKind or not all(
            _canonical_multiset(side, Material) for side in (self.inputs, self.outputs)
        ):
            raise ValueError("The marked event requires a kind and two canonical inventories")


@dataclass(frozen=True)
class SourceRelation:
    source: str
    version: str
    boundary: str
    initial: tuple[Inventory, ...]
    events: tuple[ReactionEvent, ...]
    digest: str = field(init=False, compare=False)
    materials: frozenset[Material] = field(init=False, compare=False, repr=False)

    def __post_init__(self) -> None:
        _require_labels(self.source, self.version, self.boundary)
        if (
            type(self.initial) is not tuple
            or not all(_canonical_multiset(value, Material) for value in self.initial)
            or len(set(self.initial)) != len(self.initial)
            or type(self.events) is not tuple
            or not all(type(event) is ReactionEvent for event in self.events)
            or len({event.mark for event in self.events}) != len(self.events)
        ):
            raise ValueError("The source requires distinct initial inventories and unique marked events")
        object.__setattr__(self, "initial", tuple(sorted(self.initial)))
        object.__setattr__(self, "events", tuple(sorted(self.events, key=lambda event: event.mark)))
        sides = (side for event in self.events for side in (event.inputs, event.outputs))
        materials = {material for stock in self.initial for material, _ in stock}
        materials.update(material for side in sides for material, _ in side)
        object.__setattr__(self, "materials", frozenset(materials))
        object.__setattr__(self, "digest", canonical_digest(("smartchem.research/source-relation-v1", self)))


@dataclass(frozen=True)
class Projection:
    slots: tuple[tuple[Material, str], ...]
    _by_material: Mapping[Material, str] = field(init=False, compare=False, repr=False)

    def __post_init__(self) -> None:
        if type(self.slots) is not tuple or any(
            type(item) is not tuple or len(item) != 2 or type(item[0]) is not Material
            or type(item[1]) is not str or not item[1] for item in self.slots
        ):
            raise ValueError("The projection requires explicit material-to-label pairs")
        slots = dict(self.slots)
        if len(slots) != len(self.slots):
            raise ValueError("A material coordinate has exactly one projection label")
        object.__setattr__(self, "slots", tuple(sorted(self.slots)))
        object.__setattr__(self, "_by_material", MappingProxyType(slots))

    def observe(self, stock: Inventory) -> Report:
        totals: Counter[str] = Counter()
        for material, count in stock:
            totals[self._by_material[material]] += count
        return tuple(sorted(totals.items()))


@dataclass(frozen=True)
class HistoryRequest:
    reports: tuple[Report, ...]
    actions: tuple[str, ...]
    kinds: frozenset[EventKind] = frozenset({EventKind.MODELED})

    def __post_init__(self) -> None:
        if (
            type(self.reports) is not tuple or type(self.actions) is not tuple
            or len(self.reports) != len(self.actions) + 1
            or not all(_canonical_multiset(report, str) for report in self.reports)
        ):
            raise ValueError("A history needs one more canonical report than actions")
        _require_labels(*self.actions)
        _check_kinds(self.kinds)


def _check_kinds(kinds: frozenset[EventKind]) -> None:
    if type(kinds) is not frozenset or not kinds or any(type(kind) is not EventKind for kind in kinds):
        raise ValueError("The allowed event kinds must be declared explicitly")


@dataclass(frozen=True)
class HistoryBudget:
    work: int = 100_000
    states: int = 16_384

    def __post_init__(self) -> None:
        if any(type(limit) is not int or limit < 1 for limit in (self.work, self.states)):
            raise ValueError("Both history budgets must be positive integers")


@dataclass(frozen=True)
class LiftCertificate:
    request_digest: str
    inventories: tuple[Inventory, ...]
    marks: tuple[str, ...]


@dataclass(frozen=True)
class CutCertificate:
    request_digest: str
    layers: tuple[frozenset[Inventory], ...]


class LiftStatus(str, Enum):
    LIFTED = "LIFTED"
    IMPOSSIBLE = "IMPOSSIBLE"
    UNRESOLVED = "UNRESOLVED"


@dataclass(frozen=True)
class LiftResult:
    status: LiftStatus
    work: int
    retained_states: int
    certificate: LiftCertificate | CutCertificate | None = None


class VerificationStatus(str, Enum):
    VALID = "VALID"
    INVALID = "INVALID"
    UNRESOLVED = "UNRESOLVED"


def _request_digest(source: SourceRelation, projection: Projection, request: HistoryRequest) -> str:
    if source.materials != projection._by_material.keys():
        raise ValueError("The projection must cover exactly the declared material coordinates")
    return canonical_digest(("smartchem.research/history-request-v1", source.digest, projection, request))


def _exchange(stock: Inventory, consume: Inventory, produce: Inventory) -> Inventory | None:
    quantities = Counter(dict(stock))
    quantities.subtract(dict(consume))
    if any(count < 0 for count in quantities.values()):
        return None
    quantities.update(dict(produce))
    return tuple(sorted((+quantities).items()))


def forward_incidence(event: ReactionEvent, before: Inventory) -> Inventory | None:
    """Apply one marked hyperedge against a jointly available stock vector."""
    if not _canonical_multiset(before, Material):
        raise ValueError("Expected a canonical inventory")
    return _exchange(before, event.inputs, event.outputs)


def reciprocal_incidence(event: ReactionEvent, after: Inventory) -> Inventory | None:
    """Recover the whole predecessor for this mark, when available in the incidence relation."""
    if not _canonical_multiset(after, Material):
        raise ValueError("Expected a canonical inventory")
    return _exchange(after, event.outputs, event.inputs)


def lift_history(
    source: SourceRelation, projection: Projection, request: HistoryRequest,
    *, budget: HistoryBudget = HistoryBudget(),
) -> LiftResult:
    """Find one ordered marked lift or an empty-support cut for this request."""
    digest = _request_digest(source, projection, request)
    by_action: dict[str, list[ReactionEvent]] = defaultdict(list)
    for event in source.events:
        if event.kind in request.kinds:
            by_action[event.action].append(event)
    work = 0
    retained = 0
    initial = set()
    for stock in source.initial:
        if work == budget.work:
            return LiftResult(LiftStatus.UNRESOLVED, work, retained)
        work += 1
        if projection.observe(stock) == request.reports[0]:
            if retained == budget.states:
                return LiftResult(LiftStatus.UNRESOLVED, work, retained)
            initial.add(stock)
            retained += 1
    support = frozenset(initial)
    parents: list[dict[Inventory, tuple[Inventory, str]]] = []
    for action, report in zip(request.actions, request.reports[1:]):
        if not support:
            break
        following: dict[Inventory, tuple[Inventory, str]] = {}
        for before in sorted(support):
            for event in by_action.get(action, ()):
                if work == budget.work:
                    return LiftResult(LiftStatus.UNRESOLVED, work, retained)
                work += 1
                after = _exchange(before, event.inputs, event.outputs)
                if after is None or after in following or projection.observe(after) != report:
                    continue
                if retained == budget.states:
                    return LiftResult(LiftStatus.UNRESOLVED, work, retained)
                following[after] = (before, event.mark)
                retained += 1
        parents.append(following)
        support = frozenset(following)
    if not support:
        layers = (frozenset(initial),) + tuple(frozenset(layer) for layer in parents)
        return LiftResult(LiftStatus.IMPOSSIBLE, work, retained, CutCertificate(digest, layers))
    stocks = [min(support)]
    marks = []
    for layer in reversed(parents):
        before, mark = layer[stocks[-1]]
        stocks.append(before)
        marks.append(mark)
    path = LiftCertificate(digest, tuple(reversed(stocks)), tuple(reversed(marks)))
    return LiftResult(LiftStatus.LIFTED, work, retained, path)


def _checked_image(before: Inventory, event: ReactionEvent) -> Inventory | None:
    """Independent integer balance check on the declared reactant and product multisets."""
    have = dict(before)
    consumed = dict(event.inputs)
    produced = dict(event.outputs)
    if any(have.get(material, 0) < needed for material, needed in consumed.items()):
        return None
    after = []
    for material in sorted(have.keys() | produced.keys()):
        quantity = have.get(material, 0) - consumed.get(material, 0) + produced.get(material, 0)
        if quantity:
            after.append((material, quantity))
    return tuple(after)


def verify_history(
    source: SourceRelation, projection: Projection, request: HistoryRequest,
    certificate: LiftCertificate | CutCertificate, *, trusted_source_digest: str,
    budget: HistoryBudget = HistoryBudget(),
) -> VerificationStatus:
    """Independently replay a path or inductive cut against a caller-supplied source pin."""
    invalid = VerificationStatus.INVALID
    unresolved = VerificationStatus.UNRESOLVED
    if (
        source.digest != trusted_source_digest
        or type(certificate) not in (LiftCertificate, CutCertificate)
        or certificate.request_digest != _request_digest(source, projection, request)
    ):
        return invalid
    admitted: dict[str, ReactionEvent] = {}
    by_action: dict[str, list[ReactionEvent]] = defaultdict(list)
    for event in source.events:
        if event.kind in request.kinds:
            admitted[event.mark] = event
            by_action[event.action].append(event)
    work = 0
    if isinstance(certificate, LiftCertificate):
        if (
            type(certificate.inventories) is not tuple or type(certificate.marks) is not tuple
            or len(certificate.inventories) != len(request.reports)
            or len(certificate.marks) != len(request.actions)
        ):
            return invalid
        if len(certificate.inventories) > budget.states:
            return unresolved
        for stock, report in zip(certificate.inventories, request.reports):
            if work == budget.work:
                return unresolved
            work += 1
            if not _stock_matches(stock, report, source, projection):
                return invalid
        for stock in source.initial:
            if work == budget.work:
                return unresolved
            work += 1
            if stock == certificate.inventories[0]:
                break
        else:
            return invalid
        for index, (action, mark) in enumerate(zip(request.actions, certificate.marks)):
            if work == budget.work:
                return unresolved
            work += 1
            if type(mark) is not str or mark not in admitted:
                return invalid
            event = admitted[mark]
            before, after = certificate.inventories[index:index + 2]
            if event.action != action or _checked_image(before, event) != after:
                return invalid
        return VerificationStatus.VALID

    layers = certificate.layers
    if type(layers) is not tuple or not 0 < len(layers) <= len(request.reports):
        return invalid
    if type(layers[-1]) is not frozenset or layers[-1]:
        return invalid
    retained = 0
    for index, (layer, report) in enumerate(zip(layers, request.reports)):
        if type(layer) is not frozenset:
            return invalid
        if not layer and index < len(layers) - 1:
            return invalid
        retained += len(layer)
        work += len(layer)
        if retained > budget.states or work > budget.work:
            return unresolved
        if any(not _stock_matches(stock, report, source, projection) for stock in layer):
            return invalid
    for stock in source.initial:
        if work == budget.work:
            return unresolved
        work += 1
        if projection.observe(stock) == request.reports[0] and stock not in layers[0]:
            return invalid
    for index in range(len(layers) - 1):
        action = request.actions[index]
        report = request.reports[index + 1]
        for before in sorted(layers[index]):
            for event in by_action.get(action, ()):
                if work == budget.work:
                    return unresolved
                work += 1
                after = _checked_image(before, event)
                if after is not None and after not in layers[index + 1] and projection.observe(after) == report:
                    return invalid
    return VerificationStatus.VALID


def _stock_matches(stock: Inventory, report: Report, source: SourceRelation, projection: Projection) -> bool:
    return (
        type(stock) is tuple
        and len(stock) <= len(source.materials)
        and _canonical_multiset(stock, Material)
        and all(material in source.materials for material, _ in stock)
        and projection.observe(stock) == report
    )


def modeled_step_event(
    step: ExperimentStep, *, mark: str, rule_version: str,
    material_for: Callable[[Molecule], Material],
) -> ReactionEvent:
    """Lift a recognized conserving experiment step into the modeled event class.

    ``material_for`` supplies the caller's material coordinates for each legacy molecule.
    The source relation must pin that assignment and the recognizer's rule version.
    """
    from smartchem.experiment.reaction_type_oracle import (
        recognize_reaction_type_outcome,
    )
    from smartchem.experiment.step import ExperimentStep

    if type(step) is not ExperimentStep:
        raise ValueError("Expected a conserving ExperimentStep")
    outcome = recognize_reaction_type_outcome(step)
    if not outcome.is_match or outcome.reaction_class is None:
        raise ValueError(f"The step has no admitted recognition result ({outcome.kind})")
    return ReactionEvent(
        mark, outcome.reaction_class, rule_version, step.digest, EventKind.MODELED,
        inventory(Counter(material_for(molecule) for molecule in step.reactants)),
        inventory(Counter(material_for(molecule) for molecule in step.products)),
    )
