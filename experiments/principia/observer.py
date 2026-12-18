"""Finite adaptive probe choice under explicitly declared joint access."""
from __future__ import annotations

from dataclasses import dataclass
from itertools import combinations

from smartchem.contracts import canonical_digest


@dataclass(frozen=True)
class Probe:
    name: str
    cost: int
    outcomes: tuple[str, ...]
    source_family: str


@dataclass(frozen=True)
class Rival:
    name: str
    task: str
    # None means UNKNOWN. A categorical value such as "absent" is an outcome.
    predictions: tuple[frozenset[str] | None, ...]


@dataclass(frozen=True)
class Reading:
    snapshot: str
    probe: str
    source_family: str
    outcome: str

    @property
    def digest(self) -> str:
        return canonical_digest(("smartchem.research.reading.v1", self))


@dataclass(frozen=True)
class Decision:
    cost: int
    probe: str | None
    branches: tuple[tuple[str, Decision], ...] = ()
    task: str | None = None


@dataclass(frozen=True)
class Ambiguity:
    left: str
    right: str
    common_outcomes: tuple[tuple[str, tuple[str, ...]], ...]


class ObserverBudgetExceeded(RuntimeError):
    """The exact minimax calculation did not finish in its declared aperture."""


class InconsistentEvidence(ValueError):
    """The jointly admitted observations leave no modeled rival."""


@dataclass(frozen=True)
class Observer:
    """All predictions concern one fixed snapshot under a joint probe protocol."""

    snapshot: str
    probes: tuple[Probe, ...]
    rivals: tuple[Rival, ...]

    def __post_init__(self) -> None:
        if (type(self.snapshot) is not str or not self.snapshot or not self.rivals
                or type(self.probes) is not tuple or type(self.rivals) is not tuple
                or any(type(p) is not Probe for p in self.probes)
                or any(type(r) is not Rival for r in self.rivals)):
            raise ValueError("a fixed snapshot and at least one rival are required")
        labels = [(p.name, p.source_family) for p in self.probes]
        labels.extend((r.name, r.task) for r in self.rivals)
        if any(type(label) is not str or not label for pair in labels for label in pair):
            raise ValueError("probe, source, rival and task labels must be nonempty strings")
        if len({p.name for p in self.probes}) != len(self.probes):
            raise ValueError("probe names must be unique")
        if len({r.name for r in self.rivals}) != len(self.rivals):
            raise ValueError("rival names must be unique")
        for probe in self.probes:
            if (type(probe.cost) is not int
                    or probe.cost <= 0 or not probe.outcomes or type(probe.outcomes) is not tuple
                    or any(type(value) is not str or not value for value in probe.outcomes)
                    or len(set(probe.outcomes)) != len(probe.outcomes)):
                raise ValueError("each probe needs a source, positive cost and outcome domain")
        for rival in self.rivals:
            if (type(rival.predictions) is not tuple
                    or len(rival.predictions) != len(self.probes)):
                raise ValueError("each rival must declare a task and a prediction per probe")
            for prediction, probe in zip(rival.predictions, self.probes):
                if prediction is not None and (
                    type(prediction) is not frozenset or not prediction or not prediction <= set(probe.outcomes)
                ):
                    raise ValueError("prediction is outside its declared outcome domain")

    def _outcomes(self, rival: Rival, index: int) -> frozenset[str]:
        prediction = rival.predictions[index]
        return frozenset(self.probes[index].outcomes) if prediction is None else prediction

    def survivors(self, evidence: tuple[tuple[Reading, str], ...] = ()) -> tuple[Rival, ...]:
        """Each accompanying digest must come from the caller's trusted intake."""
        # The ambiguity witness reads the same evidence again after filtering.
        # Refuse one-shot inputs at both levels before consuming any readings.
        if type(evidence) is not tuple or any(type(pair) is not tuple or len(pair) != 2 for pair in evidence):
            raise ValueError("expected a tuple of (reading, trusted digest) tuples")
        indexes = {probe.name: i for i, probe in enumerate(self.probes)}
        observed: dict[str, str] = {}
        remaining = self.rivals
        for reading, trusted_digest in evidence:
            if (type(reading) is not Reading or type(trusted_digest) is not str
                    or reading.digest != trusted_digest or reading.snapshot != self.snapshot
                    or reading.probe not in indexes):
                raise ValueError("reading is outside the pinned source or snapshot")
            index = indexes[reading.probe]
            probe = self.probes[index]
            if reading.source_family != probe.source_family or reading.outcome not in probe.outcomes:
                raise ValueError("reading is outside the declared probe contract")
            if observed.setdefault(reading.probe, reading.outcome) != reading.outcome:
                raise InconsistentEvidence("conflicting readings for one snapshot and probe")
            remaining = tuple(r for r in remaining if reading.outcome in self._outcomes(r, index))
        if not remaining:
            raise InconsistentEvidence("the observations refute the declared rival set")
        return remaining

    def ambiguities(
        self, evidence: tuple[tuple[Reading, str], ...] = (), *, max_work: int = 1_000_000,
    ) -> tuple[Ambiguity, ...]:
        """Give common outcomes that keep two distinct task verdicts possible."""
        if type(max_work) is not int or max_work < 0:
            raise ValueError("ambiguity work limit must be a nonnegative integer")
        rivals = self.survivors(evidence)
        pair_cost = 1 + sum(len(probe.outcomes) for probe in self.probes)
        if len(rivals) * (len(rivals) - 1) // 2 * pair_cost > max_work:
            raise ObserverBudgetExceeded("pair witness scan exceeds the work budget")
        witnesses = []
        observed = {reading.probe: reading.outcome for reading, _ in evidence}
        for left, right in combinations(rivals, 2):
            if left.task == right.task:
                continue
            common = tuple(
                (probe.name, (observed[probe.name],) if probe.name in observed
                 else tuple(sorted(self._outcomes(left, i) & self._outcomes(right, i))))
                for i, probe in enumerate(self.probes)
            )
            if all(outcomes for _, outcomes in common):
                witnesses.append(Ambiguity(left.name, right.name, common))
        return tuple(witnesses)

    def plan(
        self, evidence: tuple[tuple[Reading, str], ...] = (), *,
        max_beliefs: int = 10_000, max_work: int = 1_000_000,
    ) -> Decision | None:
        """Find minimum worst-case cost or establish a shared-outcome obstruction."""
        if any(type(limit) is not int or limit < 0 for limit in (max_beliefs, max_work)):
            raise ValueError("observer budgets must be nonnegative integers")
        initial = self.survivors(evidence)
        if len({r.task for r in initial}) == 1:
            return Decision(0, None, task=initial[0].task)
        # Only useful (strictly shrinking) branches enter the stack. Evaluate the
        # reachable belief DAG bottom-up so rival count need not fit recursion.
        transitions: dict[tuple[int, ...], list] = {}
        root = tuple(range(len(initial)))
        agenda = [root]
        discovered = {root}
        remaining_budget = max_beliefs
        while agenda:
            if remaining_budget == 0:
                raise ObserverBudgetExceeded("belief-state budget exhausted")
            remaining_budget -= 1
            belief = agenda.pop()
            actions = []
            transitions[belief] = actions
            if len({initial[j].task for j in belief}) == 1:
                continue
            for i, probe in enumerate(self.probes):
                max_work -= len(probe.outcomes) * (1 + len(belief))
                if max_work < 0:
                    raise ObserverBudgetExceeded("outcome enumeration exceeds the work budget")
                outcomes = {outcome: [] for outcome in probe.outcomes}
                for j in belief:
                    for outcome in self._outcomes(initial[j], i):
                        outcomes[outcome].append(j)
                children = tuple((outcome, tuple(child)) for outcome, child in outcomes.items() if child)
                if any(len(child) == len(belief) for _, child in children):
                    continue
                actions.append((probe, children))
                for _, child in children:
                    if child not in discovered:
                        if len(discovered) == max_beliefs:
                            raise ObserverBudgetExceeded("belief-state budget exhausted")
                        discovered.add(child)
                        agenda.append(child)
        best: dict[tuple[int, ...], Decision | None] = {}
        for belief in sorted(transitions, key=len):
            tasks = {initial[j].task for j in belief}
            if len(tasks) == 1:
                best[belief] = Decision(0, None, task=next(iter(tasks)))
                continue
            candidates = []
            for probe, children in transitions[belief]:
                branches = []
                for outcome, child in children:
                    decision = best[child]
                    if decision is None:
                        break
                    branches.append((outcome, decision))
                else:
                    worst = max(decision.cost for _, decision in branches)
                    candidates.append(Decision(probe.cost + worst, probe.name, tuple(branches)))
            best[belief] = min(candidates, key=lambda d: (d.cost, d.probe), default=None)
        return best[root]
