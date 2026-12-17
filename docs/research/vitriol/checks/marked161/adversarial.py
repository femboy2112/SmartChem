import random
from copy import deepcopy
from itertools import product
from dataclasses import replace
from experiments import vitriol_marked as vm
from smartchem.contracts import canonical_digest

# Independent stocks by site counts. No provider code or source inventory constants.
species = ("acid", "water", "bicarbonate", "hydronium", "lactate", "carbonic")
order = ("donate", "accept", "direct")
delta = ((-1, -1, 0, 1, 1, 0), (0, 1, -1, -1, 0, 1), (-1, 0, -1, 0, 1, 1))


def counts(v):
    return {k: n for k, n in zip(species, v) if n}


def game(begin, end, depth, cap):
    outputs = [()] if begin == end else []
    attempted = 0
    reached = {(): begin}
    for n in range(1, depth + 1):
        after = {}
        for w in product(range(3), repeat=n):
            if w[:-1] not in reached:
                continue
            if attempted == cap:
                return ("INCOMPLETE", attempted, tuple(outputs))
            attempted += 1
            stock = tuple(a + b for a, b in zip(reached[w[:-1]], delta[w[-1]]))
            if min(stock) >= 0:
                after[w] = stock
                if stock == end:
                    outputs.append(tuple(order[i] for i in w))
        reached = after
    return ("EXHAUSTED", attempted, tuple(outputs))


rng = random.Random(20261217)
r = 0
for t in range(50):
    b = tuple(rng.choice([0, 1, 1, 2]) for _ in species)
    e = b
    for _ in range(rng.randrange(6)):
        nxt = tuple(a + x for a, x in zip(e, rng.choice(delta)))
        if min(nxt) >= 0:
            e = nxt
    depth = rng.randrange(6)
    cap = rng.choice((0, 1, 2, 3, 4, 8, 13, 20, 49, 120, 364))
    args = counts(b), counts(e)
    opts = {"depth": depth, "work": cap}
    expected = game(b, e, depth, cap)
    actual = vm.search(*args, **opts)
    assert (actual.status, actual.work, actual.routes) == expected
    assert vm.verify_search(actual, *args, **opts)
    assert not vm.verify_search(replace(actual, work=actual.work + 1), *args, **opts)
    for word in actual.routes:
        rec = vm.decompile(counts(e), word)
        assert rec["initial"] == counts(b) and vm.verify(
            rec, initial=counts(b), marks=word
        )
        r += 1
print(
    "seed 20261217: 50 BFS cases, visited prefix and reverse map checks", r, flush=True
)
base = vm.demo()
cases = 0
for where, field, value in (
    ("edges", "atom_map", []),
    ("edges", "charge_shifts", []),
    ("edges", "bond_edits", []),
    ("nodes", "tetrahedral", []),
    ("nodes", "configuration", "UNKNOWN"),
    ("nodes", "charge", True),
    ("nodes", "smiles", "C"),
    ("nodes", "legacy", {}),
    ("nodes", "atoms", []),
    ("nodes", "bonds", []),
):
    for i, row in enumerate(base[where]):
        if row[field] == value:
            continue
        altered = deepcopy(base)
        altered[where][i][field] = value
        altered.pop("receipt_digest")
        altered["receipt_digest"] = canonical_digest(altered)
        assert not vm.verify(
            altered, initial=base["initial"], marks=("donate", "accept")
        )
        cases += 1
print("rehashed semantic mutants rejected", cases, flush=True)
