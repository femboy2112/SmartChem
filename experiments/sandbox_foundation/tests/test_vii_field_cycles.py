"""A divergence-free transfer mutant on a hole invisible to cell totals."""

from fractions import Fraction
from itertools import pairwise

from experiments.vitriol import field

RING = (0, 1, 2, 5, 8, 7, 6, 3, 0)
CUT = (3, 6)
WALLS = ((1, 4), (3, 4), (4, 5), (4, 7))
LIMIT = Fraction(1, 10**12)


def _signed(edges, tail, head):
    return edges[tail, head] if tail < head else -edges[head, tail]


def _incidence(edges):
    # One exact signed pair per oriented face. No units or basis changes.
    delta = [Fraction(0)] * 9
    for (tail, head), transfer in edges.items():
        delta[tail] -= transfer
        delta[head] += transfer
    assert sum(delta) == 0
    return delta


def _circulation(edges):
    return sum(_signed(edges, a, b) for a, b in pairwise(RING))


def test_hole_cycle_cannot_be_reconstructed_from_node_ledger():
    s = field.example()
    s.update(
        nx=3,
        ny=3,
        dt_s=0.25,
        scheme="monolithic",
        initial_mol={"A": [0.01] + [0] * 8, "B": [0] * 9, "S": [0] * 9},
        conductance_L_s={"A": 0.25, "B": 0.25},
        reactive_cells=[],
        forward_s=0,
        reverse_s=0,
        dissolution_s=0,
        walls=[list(e) for e in WALLS],
        valves=[list(CUT)],
        inlet_mol_s=[0] * 9,
        outlet_L_s=[0] * 9,
        stages=[{"steps": 2, "open": [list(CUT)]}, {"steps": 2, "open": []}],
    )
    result = field.run(s)["result"]
    perimeter = {tuple(sorted(e)) for e in pairwise(RING)}
    expected = perimeter.union(WALLS)
    for stage, ledger in enumerate(result["ledgers"]):
        active = perimeter if stage == 0 else perimeter - {CUT}
        # Euler cycle rank with two components (perimeter and sealed center).
        assert len(active) - 9 + 2 == 1 - stage
        for f in result["frames"]:
            if f["stage"] == stage:
                assert {
                    (e["tail"], e["head"])
                    for e in f["faces"]
                    if e["state"] in ("VALVE_OPEN", "OPEN")
                } == active
        balance = ledger["reference_integrals"]
        assert len(balance["faces"]) == len(expected)
        for species in "ABS":
            edges = {
                (e["tail"], e["head"]): Fraction(e["transfer_mol"][species])
                for e in balance["faces"]
            }
            assert edges.keys() == expected
            assert all(edges[e] == 0 for e in expected - active)
            delta = _incidence(edges)
            change = balance["change_mol"][species]
            assert all(abs(u - Fraction(v)) <= LIMIT for u, v in zip(delta, change))
            if stage == 0:
                print(species, "open cycle residual mol", _circulation(edges))
                assert abs(_circulation(edges)) <= LIMIT
            if stage == 0 and species == "B":
                assert all(value == 0 for value in edges.values())
                # All edges on this loop use the same k/V, so the transfer
                # sum is a telescoping potential difference. A forged
                # circulation has zero divergence even at the corner nodes.
                quantum = Fraction(1, 2**20)
                for i, j in pairwise(RING):
                    key = tuple(sorted((i, j)))
                    edges[key] += quantum if i < j else -quantum
                assert _incidence(edges) == delta
                print("forged B circulation mol", _circulation(edges))
                assert _circulation(edges) == 8 * quantum > LIMIT
