"""Future-safe finite branching quotients for declared research tasks."""
from __future__ import annotations

from collections import Counter, defaultdict
from collections.abc import Iterator
from dataclasses import dataclass

from smartchem.contracts import canonical_digest


@dataclass(frozen=True)
class Step:
    request: str
    effect: tuple[str, ...]
    cost: int
    target: str

    def __post_init__(self) -> None:
        if (type(self.request) is not str or not self.request
                or type(self.target) is not str or not self.target
                or type(self.cost) is not int or self.cost < 0
                or not _report(self.effect)):
            raise ValueError("invalid outcome row")


@dataclass(frozen=True)
class State:
    key: str
    observation: tuple[str, ...]
    steps: tuple[Step, ...] = ()

    def __post_init__(self) -> None:
        if (type(self.key) is not str or not self.key or not _report(self.observation)
                or type(self.steps) is not tuple or any(type(s) is not Step for s in self.steps)):
            raise ValueError("invalid state record")


def _report(value: tuple[str, ...]) -> bool:
    return type(value) is tuple and all(type(part) is str for part in value)


@dataclass(frozen=True)
class Machine:
    """Each step is one whole joint outcome, with one row per witness."""

    source_digest: str
    states: tuple[State, ...]
    ordered: bool = True

    def __post_init__(self) -> None:
        if (type(self.source_digest) is not str or not self.source_digest
                or type(self.ordered) is not bool or type(self.states) is not tuple
                or any(type(state) is not State for state in self.states)):
            raise ValueError("declare a source and observation order")
        keys = {state.key for state in self.states}
        if not keys or len(keys) != len(self.states):
            raise ValueError("state keys must be nonempty and unique")
        for state in self.states:
            if any(step.target not in keys for step in state.steps):
                raise ValueError("outcome target is outside the state domain")

    @property
    def digest(self) -> str:
        return canonical_digest((
            "smartchem.research.branching.v1", self.source_digest, self.ordered,
            tuple(sorted(self.states, key=lambda state: state.key)),
        ))


@dataclass(frozen=True)
class Quotient:
    machine_digest: str
    blocks: tuple[tuple[str, ...], ...]


@dataclass(frozen=True)
class Distinction:
    """A depth-zero report or a count in one preceding observation block."""

    depth: int
    request: str | None = None
    effect: tuple[str, ...] = ()
    cost: int = 0
    position: int = 0
    successor_block: tuple[str, ...] = ()
    counts: tuple[int, int] | None = None
    observations: tuple[tuple[str, ...], tuple[str, ...]] | None = None


class RefinementBudgetExceeded(RuntimeError):
    """Finite refinement stopped before reaching a verdict."""


def _rows(state: State, blocks: dict[str, int], ordered: bool) -> Counter:
    positions: Counter[str] = Counter()
    rows: Counter = Counter()
    for step in state.steps:
        position = positions[step.request] if ordered else 0
        positions[step.request] += 1
        rows[step.request, step.effect, step.cost, position, blocks[step.target]] += 1
    return rows


def _blocks(signatures: dict[str, object]) -> tuple[tuple[str, ...], ...]:
    members: dict[object, list[str]] = defaultdict(list)
    for key in sorted(signatures):
        members[signatures[key]].append(key)
    return tuple(tuple(block) for block in members.values())


def _index(blocks: tuple[tuple[str, ...], ...]) -> dict[str, int]:
    return {key: number for number, block in enumerate(blocks) for key in block}


def _refine(machine: Machine, max_work: int) -> Iterator[tuple[tuple[str, ...], ...]]:
    if type(max_work) is not int or max_work < 0:
        raise ValueError("refinement budget must be a nonnegative integer")
    scan = len(machine.states) + sum(len(state.steps) for state in machine.states)
    if max_work < len(machine.states):
        raise RefinementBudgetExceeded("initial report scan exceeds the work budget")
    remaining = max_work - len(machine.states)
    blocks = _blocks({state.key: state.observation for state in machine.states})
    yield blocks
    while len(blocks) < len(machine.states):
        if remaining < scan:
            raise RefinementBudgetExceeded("next refinement pass exceeds the work budget")
        remaining -= scan
        index = _index(blocks)
        refined = _blocks({
            state.key: (index[state.key], frozenset(_rows(state, index, machine.ordered).items()))
            for state in machine.states
        })
        if refined == blocks:
            break
        yield refined
        blocks = refined


def minimize(machine: Machine, *, max_work: int = 100_000) -> Quotient:
    for blocks in _refine(machine, max_work):
        pass
    return Quotient(machine.digest, blocks)


def verify_quotient(machine: Machine, quotient: Quotient, *, trusted_source: str) -> bool:
    """Check soundness by direct equality of response vectors in each fiber."""
    if trusted_source != machine.source_digest or quotient.machine_digest != machine.digest:
        return False
    if type(quotient.blocks) is not tuple or any(not _report(block) for block in quotient.blocks):
        return False
    states = {state.key: state for state in machine.states}
    index = _index(quotient.blocks)
    if set(states) != set(index) or sum(map(len, quotient.blocks)) != len(index):
        return False
    for block in quotient.blocks:
        if not block:
            return False
        signatures = []
        for key in block:
            state = states[key]
            by_request: dict[str, list] = defaultdict(list)
            for step in state.steps:
                by_request[step.request].append((step.effect, step.cost, index[step.target]))
            vectors = tuple(sorted(
                (request, tuple(rows if machine.ordered else sorted(rows)))
                for request, rows in by_request.items()
            ))
            signatures.append((state.observation, vectors))
        if any(signature != signatures[0] for signature in signatures[1:]):
            return False
    return True


def distinguish(
    machine: Machine, left: str, right: str, *, max_work: int = 100_000
) -> Distinction | None:
    """Return a minimum-depth branching test for this ordered or counted task."""
    states = {state.key: state for state in machine.states}
    pair = states[left], states[right]
    previous = None
    for depth, blocks in enumerate(_refine(machine, max_work)):
        index = _index(blocks)
        if index[left] != index[right]:
            if previous is None:
                return Distinction(0, observations=(pair[0].observation, pair[1].observation))
            prior = _index(previous)
            a, b = (_rows(state, prior, machine.ordered) for state in pair)
            outcome = min(row for row in a.keys() | b.keys() if a[row] != b[row])
            request, effect, cost, position, target_block = outcome
            return Distinction(
                depth, request, effect, cost, position, previous[target_block],
                counts=(a[outcome], b[outcome]),
            )
        previous = blocks
    return None
