"""Independent structure and history oracle. Run from checkout with PYTHONPATH=."""
from __future__ import annotations

import json
from collections import Counter
from functools import reduce
from itertools import combinations

from rdkit import Chem

from experiments import vitriol_provider as vp

# Independent declarative incidence used to select the endpoints and all marks.
CASES = {
    "S": ("water", "S"), "R": ("water", "R"),
    "S18": ("water18", "S18"), "R18": ("water18", "R18"),
    "move": ("water", None), "move18": ("water18", None),
}


def atoms(mol):
    return [(a.GetSymbol(), a.GetFormalCharge(), a.GetIsotope() or None) for a in mol.GetAtoms()]


def order(mol, i, j):
    bond = mol.GetBondBetweenAtoms(i, j)
    return int(bond.GetBondTypeAsDouble()) if bond else 0


def check_cip(name, mol, indices):
    # Remove any previously calculated labels. Renumberings must recalculate.
    for item in [*mol.GetAtoms(), *mol.GetBonds()]:
        if item.HasProp("_CIPCode"):
            item.ClearProp("_CIPCode")
    Chem.AssignCIPLabels(mol)
    centres = {indices[a.GetIdx()]: a.GetProp("_CIPCode") for a in mol.GetAtoms() if a.HasProp("_CIPCode")}
    geometry = {
        tuple(sorted((indices[b.GetBeginAtomIdx()], indices[b.GetEndAtomIdx()]))): b.GetProp("_CIPCode")
        for b in mol.GetBonds() if b.HasProp("_CIPCode")
    }
    assert centres == ({3: name[0]} if name in ("R", "R18", "S", "S18") else {})
    assert geometry == ({(3, 4): "E"} if name == "fumarate" else {})


def parse(node):
    name = node["id"].split("/")[1]
    mol = Chem.AddHs(Chem.MolFromSmiles(node["smiles"]))
    assert atoms(mol) == [(a["element"], a["charge"], a["isotope"]) for a in node["atoms"]]
    n = mol.GetNumAtoms()
    assert Chem.GetFormalCharge(mol) == node["charge"] == (0 if name.startswith("water") else -2)
    assert [[i, j, order(mol, i, j)] for i, j in combinations(range(n), 2) if order(mol, i, j)] == node["bonds"]
    check_cip(name, mol, list(range(n)))
    rev = list(reversed(range(n)))
    check_cip(name, Chem.RenumberAtoms(mol, rev), rev)
    return mol


def check_transport(source, target, mapping):
    n = source.GetNumAtoms()
    assert n == target.GetNumAtoms() and sorted(mapping) == list(range(n))
    reordered_target = Chem.RenumberAtoms(target, mapping)
    assert atoms(source) == atoms(reordered_target)
    diff = []
    for i, j in combinations(range(n), 2):
        old, new = order(source, i, j), order(reordered_target, i, j)
        if old != new:
            diff.append([i, j, old, new])
    return diff


def ledger(molecules, frame):
    return Counter(
        entry
        for material, count in frame.items()
        for _ in range(count)
        for entry in atoms(molecules[material])
    )


def main():
    if not __debug__:
        raise RuntimeError("run without -O to enforce assertions")
    graph = vp.run(vp.example())["result"]
    mols = {node["id"]: parse(node) for node in graph["nodes"]}
    assert len(mols) == 14
    marks = []
    for site, other in (("A/", "B/"), ("B/", "A/")):
        for letter, (water, result) in CASES.items():
            mark = site + letter
            inputs = ([site + "fumarate"] if result else []) + [site + water]
            outputs = [site + result if result else other + water]
            before, after = dict.fromkeys(inputs, 1), dict.fromkeys(outputs, 1)
            req = {**vp.example(), "initial": before, "marks": [mark]}
            record = vp.run(req)
            g = record["result"]
            assert g["frames"] == [before, after]
            assert ledger(mols, before) == ledger(mols, after)
            assert g["nodes"] == graph["nodes"]
            edge, = g["edges"]
            assert edge["inputs"] == inputs and edge["outputs"] == outputs
            src = reduce(Chem.CombineMols, (mols[k] for k in inputs))
            dst = mols[outputs[0]]
            fwd, inv = edge["atom_map"], edge["inverse_atom_map"]
            forward = check_transport(src, dst, fwd)
            reverse = check_transport(dst, src, inv)
            assert [inv[i] for i in fwd] == list(range(len(fwd)))
            assert forward == edge["bond_edits"]
            assert reverse == sorted([
                [*sorted((fwd[i], fwd[j])), new, old] for i, j, old, new in forward
            ])
            assert len(forward) == (4 if result else 0)
            assert not any(edge["charge_shifts"])
            back = {"schema": vp.SCHEMA, "operation": "decompile", "marks": [mark], "final": after}
            assert vp.run(back)["result"] == g
            marks.append(mark)
    print(json.dumps({
        "rdkit": Chem.rdBase.rdkitVersion, "source_digest": graph["source_digest"],
        "rdkit_structures_and_renumberings": 2 * len(mols),
        "passed_both_map_directions_and_ledger": marks,
    }, sort_keys=True))


if __name__ == "__main__":
    main()
