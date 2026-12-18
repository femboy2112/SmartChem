"""Optional RDKit explicit-H verification of the single formal graph witness."""

import platform
from itertools import combinations

from rdkit import Chem, rdBase

from experiments.vitriol import bridge


def graph(spelling):
    m = Chem.AddHs(Chem.MolFromSmiles(spelling))
    atoms = [
        (a.GetSymbol(), a.GetIsotope() or None, a.GetFormalCharge())
        for a in m.GetAtoms()
    ]
    bonds = sorted(
        [*sorted((b.GetBeginAtomIdx(), b.GetEndAtomIdx())), b.GetBondTypeAsDouble()]
        for b in m.GetBonds()
    )
    return m, atoms, bonds


def order(m, i, j):
    edge = m.GetBondBetweenAtoms(i, j)
    return edge.GetBondTypeAsDouble() if edge is not None else 0


def main():
    if not __debug__:
        raise RuntimeError("enable assertions")
    print("Python", platform.python_version(), "RDKit", rdBase.rdkitVersion)
    record = bridge.run(bridge.example())
    print("verification", record["verification"])
    formal = record["formal"]
    molecules = []
    for node, text in zip(
        formal["nodes"], ("CC(=O)O", "O", "CC(=O)[O-]", "[OH3+]"), strict=True
    ):
        m, atoms, bonds = graph(text)
        assert atoms == [
            (a["element"], a["isotope"], a["charge"]) for a in node["atoms"]
        ]
        assert bonds == node["bonds"]
        print(node["id"], atoms, bonds)
        molecules.append(m)
    left = Chem.CombineMols(*molecules[:2])
    right = Chem.CombineMols(*molecules[2:])
    p = formal["atom_map"]
    assert left.GetNumAtoms() == right.GetNumAtoms() == 11
    assert sorted(p) == list(range(11))
    shifts = []
    edits = []
    for i, j in enumerate(p):
        a, b = left.GetAtomWithIdx(i), right.GetAtomWithIdx(j)
        assert (a.GetAtomicNum(), a.GetIsotope()) == (b.GetAtomicNum(), b.GetIsotope())
        shifts.append(b.GetFormalCharge() - a.GetFormalCharge())
    for i, j in combinations(range(11), 2):
        old, new = order(left, i, j), order(right, p[i], p[j])
        if old != new:
            edits.append([i, j, old, new])
    assert shifts == formal["charge_shifts"] and edits == formal["bond_edits"]
    print("PASS", p, shifts, edits)


if __name__ == "__main__":
    main()
