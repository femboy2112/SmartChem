"""Work-indexed recursion on one frozen, finite, ordered observation machine.

One unit of logical search work visits one node in preorder, including rejected
leaves. Step costs remain attached to the emitted evidence. A node is determined
by its complete machine state and the remaining request sequence. External
history or ancestor restrictions must already be encoded in that state.
"""
from __future__ import annotations

from collections import defaultdict
from collections.abc import Callable
from dataclasses import dataclass

from smartchem.contracts import canonical_digest

from .quotient import Machine, Quotient, RefinementBudgetExceeded, Step, verify_quotient


@dataclass(frozen=True)
class Task:
    start: str
    requests: tuple[str, ...]
    goal: tuple[str, ...]
    max_work: int
    max_results: int

    def __post_init__(self) -> None:
        if (type(self.start) is not str or not self.start
                or type(self.requests) is not tuple or len(self.requests) > 64
                or any(type(q) is not str or not q for q in self.requests)
                or type(self.goal) is not tuple or any(type(x) is not str for x in self.goal)
                or type(self.max_work) is not int or not 0 <= self.max_work <= 10_000_000
                or type(self.max_results) is not int or not 1 <= self.max_results <= 4096):
            raise ValueError("invalid task, horizon or search budget")


@dataclass(frozen=True)
class Cursor:
    """Retain the digest separately when persisting the previous output page."""
    contract: str
    work: int
    produced: int

    @property
    def digest(self) -> str:
        return canonical_digest(("smartchem.research.cursor.v1", self))


Path = tuple[tuple[int, Step], ...]


@dataclass(frozen=True)
class Page:
    """Only paths emitted on this page. Work and produced counts are cumulative."""
    contract: str
    paths: tuple[Path, ...]
    status: str
    work: int
    produced: int

    @property
    def cursor(self) -> Cursor | None:
        if self.status in ("CANCELLED", "PAUSED"):
            return Cursor(self.contract, self.work, self.produced)
        return None


@dataclass(frozen=True)
class _Span:
    visits: int
    matches: int


class Search:
    """Prepare once for a frozen task. No external cache or code is loaded.

    A supplied partition is checked independently. Only the subtree size and
    match count are shared. Every emitted row comes from the literal state.
    """
    def __init__(
        self, machine: Machine, task: Task, *, indexed: bool = True,
        quotient: Quotient | None = None, max_cells: int = 250_000,
    ):
        if (type(machine) is not Machine or not machine.ordered or type(task) is not Task
                or type(indexed) is not bool or type(max_cells) is not int
                or not 1 <= max_cells <= 1_000_000):
            raise ValueError("ordered machine, task and bounded preparation required")
        size = len(machine.states) + sum(len(state.steps) for state in machine.states)
        if size > max_cells:
            raise RefinementBudgetExceeded("machine exceeds preparation budget")
        self._task = task
        self._states = {s.key: s for s in machine.states}
        if task.start not in self._states:
            raise ValueError("initial state outside the machine")
        self._contract = canonical_digest(("smartchem.research.preorder.v1", machine.digest, task))
        if quotient is None:
            self._rep = {s.key: s.key for s in machine.states}
        else:
            if (not indexed or type(quotient) is not Quotient
                    or not verify_quotient(machine, quotient, trusted_source=machine.source_digest)):
                raise ValueError("unsafe quotient for this machine")
            self._rep = {key: block[0] for block in quotient.blocks for key in block}
        self._rows: dict[tuple[str, str], list[Step]] = defaultdict(list)
        for state in machine.states:
            for step in state.steps:
                self._rows[state.key, step.request].append(step)
        self._spans: dict[tuple[str, int], _Span] = {}
        if indexed:
            remaining = max_cells - size

            def prepare(key: str, depth: int) -> _Span:
                nonlocal remaining
                alias = self._rep[key]
                existing = self._spans.get((alias, depth))
                if existing is not None:
                    return existing
                final = depth == len(task.requests)
                rows = () if final else self._rows.get((alias, task.requests[depth]), ())
                remaining -= 1 + len(rows)
                if remaining < 0:
                    raise RefinementBudgetExceeded("suffix index exceeds preparation budget")
                visits = 1
                matches = int(final and self._states[alias].observation == task.goal)
                for step in rows:
                    child = prepare(step.target, depth + 1)
                    visits += child.visits
                    matches += child.matches
                span = _Span(visits, matches)
                self._spans[alias, depth] = span
                return span

            prepare(task.start, 0)

    @property
    def retained_spans(self) -> int:
        return len(self._spans)

    def run(
        self, *, quantum: int | None = None, resume: tuple[Cursor, str] | None = None,
        cancelled: Callable[[], bool] | None = None,
    ) -> Page:
        """Traverse exactly one page. The resume digest must come from trusted storage.

        A quantum bounds new logical visits. Cancellation is cooperative at
        subtree boundaries, including before skipping any null subtree.
        """
        task = self._task
        start = produced = 0
        if resume is not None:
            cursor, pin = resume
            if (type(cursor) is not Cursor or type(pin) is not str or cursor.digest != pin
                    or cursor.contract != self._contract
                    or type(cursor.work) is not int or not 0 <= cursor.work < task.max_work
                    or type(cursor.produced) is not int or not 0 <= cursor.produced < task.max_results
                    or cursor.produced > cursor.work):
                raise ValueError("invalid resume pin, contract or cursor")
            start, produced = cursor.work, cursor.produced
        end = task.max_work
        if quantum is not None:
            if type(quantum) is not int or quantum < 1:
                raise ValueError("positive integer quantum required")
            end = min(end, start + quantum)
        limit = "WORK_LIMIT" if end == task.max_work else "PAUSED"
        paths: list[Path] = []
        work = 0

        def walk(key: str, path: Path) -> str | None:
            nonlocal work, produced
            if work == end:
                return limit
            depth = len(path)
            span = self._spans.get((self._rep[key], depth))
            if span and work + span.visits <= start:
                work += span.visits
                return None
            if cancelled is not None and cancelled():
                # Traversal may be rebuilding the path to a previous cursor.
                # Never roll that cursor back or skip beyond it on cancellation.
                work = max(work, start)
                return "CANCELLED"
            if span and not span.matches:
                # The cut may lie inside this subtree. Charge only its prefix.
                if span.visits > end - work:
                    work = end
                    return limit
                work += span.visits
                return None
            work += 1
            if depth == len(task.requests):
                if work > start and self._states[key].observation == task.goal:
                    paths.append(path)
                    produced += 1
                    if produced == task.max_results:
                        return "RESULT_LIMIT"
                return None
            for position, step in enumerate(self._rows.get((key, task.requests[depth]), ())):
                stop = walk(step.target, (*path, (position, step)))
                if stop is not None:
                    return stop
            return None

        status = walk(task.start, ()) or "EXHAUSTED"
        return Page(self._contract, tuple(paths), status, work, produced)
