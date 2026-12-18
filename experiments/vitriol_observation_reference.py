"""Finite independent checks of fixed-snapshot minimax and counted branching.

The two references enumerate latent reading vectors and expand observation
trees. They share the declarations, but avoid the observer's rival-set DAG
and the quotient's iterative partition refinement.
"""
from __future__ import annotations

import json
import platform
from functools import lru_cache
from hashlib import sha256
from itertools import combinations, product
from math import inf
from pathlib import Path
from random import Random

from smartchem.contracts import canonical_digest

from .principia.observer import Observer, Probe, Reading, Rival
from .principia.quotient import (
    Machine,
    State,
    Step,
    distinguish,
    minimize,
    verify_quotient,
)

SEED = 706013


def _snapshot(rng, n):
    probes = tuple(
        Probe(f"P{i}", rng.randrange(1, 10), tuple("abc"[:rng.randrange(1, 4)]), "family")
        for i in range(rng.randrange(1, 6))
    )

    def predict(probe):
        choices = [
            frozenset(row) for k in range(1, len(probe.outcomes) + 1)
            for row in combinations(probe.outcomes, k)
        ]
        return rng.choice([None, *choices])

    rivals = tuple(Rival(str(j), rng.choice("ABC"), tuple(map(predict, probes))) for j in range(n))
    observer = Observer("snapshot", probes, rivals)
    # Only generate evidence with a known surviving explanation.
    witness = rng.choice(rivals)
    readings = tuple(
        Reading(observer.snapshot, probe.name, probe.source_family,
                rng.choice(tuple(sorted(witness.predictions[i] or probe.outcomes))))
        for i, probe in enumerate(probes) if rng.randrange(4) == 0
    )
    return observer, readings


def _check_observer(observer, readings):
    pinned = {r.probe: r.outcome for r in readings}
    probes = observer.probes
    domains = [(pinned[p.name],) if p.name in pinned else p.outcomes for p in probes]
    # A hidden state fixes all readings in advance. Querying a probe
    # partitions these records by that coordinate and consumes the probe.
    records = {
        (r.task, row) for r in observer.rivals for row in product(*domains)
        if all(s is None or y in s for y, s in zip(row, r.predictions))
    }

    @lru_cache(None)
    def cost(states, unused):
        if len({task for task, _ in states}) == 1:
            return 0
        best = inf
        for i in unused:
            groups = {}
            for task, row in states:
                groups.setdefault(row[i], set()).add((task, row))
            if len(groups) > 1:
                worst = max(cost(frozenset(group), unused - {i}) for group in groups.values())
                best = min(best, probes[i].cost + worst)
        return best

    reference = cost(frozenset(records), frozenset(range(len(probes))))
    evidence = tuple((r, r.digest) for r in readings)
    actual = observer.plan(evidence)
    if (actual.cost if actual is not None else inf) != reference:
        raise ValueError("minimax cost disagrees with complete reading vectors")
    if bool(observer.ambiguities(evidence)) != (reference == inf):
        raise ValueError("ambiguity existence disagrees with complete reading vectors")
    return reference == inf


def _machine(rng, n, ordered):
    keys = list(map(str, range(n)))
    states = tuple(
        State(key, (rng.choice("OA"),), tuple(
            Step(rng.choice("XY"), (rng.choice("CD"),), rng.randrange(3), rng.choice(keys))
            for _ in range(rng.randrange(5))
        )) for key in keys
    )
    return Machine("trusted", states, ordered)


def _check_quotient(machine):
    proof = minimize(machine)
    if not verify_quotient(machine, proof, trusted_source="trusted"):
        raise ValueError("partition rejected by direct checker")
    states = {s.key: s for s in machine.states}

    @lru_cache(None)
    def tree(key, depth):
        state = states[key]
        if depth == 0:
            return state.observation
        children = []
        for request in "XY":
            rows = [(r.effect, r.cost, tree(r.target, depth - 1)) for r in state.steps if r.request == request]
            children.append(tuple(rows if machine.ordered else sorted(rows)))
        return state.observation, tuple(children)

    pairs = 0
    for left, right in combinations(states, 2):
        # Each additional distinguishing depth splits at least one block.
        depth = next((d for d in range(len(states)) if tree(left, d) != tree(right, d)), None)
        actual = distinguish(machine, left, right)
        if (None if actual is None else actual.depth) != depth:
            raise ValueError("minimum separating depth disagrees with expanded trees")
        if any(left in block and right in block for block in proof.blocks) != (depth is None):
            raise ValueError("quotient disagrees with expanded trees")
        pairs += 1
    return pairs


def run():
    rng = Random(SEED)
    corpus = sha256()
    snapshots = ambiguous = machines = pairs = 0
    for n in range(2, 7):
        for _ in range(350):
            case = _snapshot(rng, n)
            corpus.update(canonical_digest(case).encode("ascii"))
            ambiguous += _check_observer(*case)
            snapshots += 1
    for ordered in (True, False):
        for n in range(1, 8):
            for _ in range(90):
                machine = _machine(rng, n, ordered)
                corpus.update(machine.digest.encode("ascii"))
                pairs += _check_quotient(machine)
                machines += 1
    here = Path(__file__).parent
    paths = [Path(__file__).name, "principia/observer.py", "principia/quotient.py"]
    return {
        "scope": "synthetic fixed-snapshot tasks and finite per-request observation trees",
        "python": platform.python_version(), "seed": SEED,
        "source_sha256": {name: sha256((here / name).read_bytes()).hexdigest() for name in paths},
        "corpus_sha256": corpus.hexdigest(), "snapshots": snapshots, "ambiguous_snapshots": ambiguous,
        "machines": machines, "state_pairs": pairs, "disagreements": 0,
    }


if __name__ == "__main__":
    print(json.dumps(run(), indent=2, sort_keys=True))
