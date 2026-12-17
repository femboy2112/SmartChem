"""Optional independent structure cross-check. Run with the depiction extra.

The finite corpus includes localized constitution, direct charge labels, isotopes,
configuration omissions, port permutations and correlated tetrahedral marks.
RDKit provides a separate graph implementation, with no authority over physics.
"""
from __future__ import annotations

import json
from itertools import combinations, permutations, product

from rdkit import Chem, rdBase

from smartchem.contracts import canonical_digest
from smartchem.identity import MatchLayer

from .principia.carrier import ResearchIdentityPolicy, parse_marked_smiles
from .vitriol_marked import IDENTITY, demo


def _require(ok, context):
    if not ok:
        raise ValueError(f"reference mismatch in {context!r}")


def _orbits():
    for bits in product(("@", "@@"), repeat=4):
        a, b, c, d = (f"([C{bit}H](C)N)" for bit in bits)
        yield f"c1{a}c{b}cc{c}c{d}c1"


def _ports():
    for a, b, c, d in permutations(("F", "Cl", "Br", "I")):
        for sense in ("@", "@@"):
            yield f"{a}[C{sense}]({b})({c}){d}"


# Each cohort has an explicit partition size. All pairwise relations must
# also agree, so matching counts with different groupings fail the check.
COHORTS = (
    ("localized", MatchLayer.CONSTITUTION, 4, (
        "CC1=C(C)C=CC=CC=C1", "CC1=CC=CC=CC=C1C",
        "CC1=C(C)C(C)=C(C)C=CC=C1", "CC1=CC=CC=C(C)C(C)=C1C",
    )),
    ("charge", MatchLayer.CONSTITUTION, 2, ("[O-][O+]", "[O+][O-]", "[O][O]")),
    ("labels", MatchLayer.ISOTOPIC, 4, (
        "[13CH3][C@H](O)C(=O)O", "O=C(O)[C@@H](O)[13CH3]",
        "[13CH3][C@@H](O)C(=O)O", "C[C@H](O)C(=O)O", "C[13C@H](O)C(=O)O",
    )),
    ("alkene", MatchLayer.ISOTOPIC, 2, ("F/C=C/Cl", r"Cl\C=C\F", r"F\C=C\Cl", r"Cl/C=C\F")),
    ("ports", MatchLayer.ISOTOPIC, 2, tuple(_ports())),
    ("joint", MatchLayer.ISOTOPIC, 7, tuple(_orbits())),
)
OMITTED = ("FC=CCl", "CC(O)C(=O)O", "[13CH3]C(O)C(=O)O")


def run():
    cohorts = {}
    for name, layer, expected, samples in COHORTS:
        policy = ResearchIdentityPolicy(layer)
        projected = [policy.key(parse_marked_smiles(s)) for s in samples]
        reference = [Chem.MolToSmiles(Chem.MolFromSmiles(s), isomericSmiles=True) for s in samples]
        _require(None not in projected and len(set(projected)) == len(set(reference)) == expected, name)
        pairs = 0
        for i, j in combinations(range(len(samples)), 2):
            _require((projected[i] == projected[j]) == (reference[i] == reference[j]), (samples[i], samples[j]))
            pairs += 1
        cohorts[name] = {"classes": expected, "pairs": pairs, "spellings": len(samples)}
    for text in OMITTED:
        sites = Chem.FindPotentialStereo(Chem.MolFromSmiles(text))
        _require(any(s.specified == Chem.StereoSpecified.Unspecified for s in sites), text)
        _require(IDENTITY.key(parse_marked_smiles(text)) is None, text)

    # RDKit builds explicit H vertices independently from each registry spelling.
    record = demo()
    for node in record["nodes"]:
        mol = Chem.AddHs(Chem.MolFromSmiles(node["smiles"]))
        atoms = [(a.GetSymbol(), a.GetIsotope() or None, a.GetFormalCharge()) for a in mol.GetAtoms()]
        bonds = sorted([*sorted((e.GetBeginAtomIdx(), e.GetEndAtomIdx())), e.GetBondTypeAsDouble()]
                       for e in mol.GetBonds())
        declared = [(a["element"], a["isotope"], a["charge"]) for a in node["atoms"]]
        _require(atoms == declared and bonds == node["bonds"], node["id"])
    return {
        "reference": "RDKit", "version": rdBase.rdkitVersion, "scope": "structural comparisons only",
        "corpus_digest": canonical_digest((COHORTS, OMITTED)), "cohorts": cohorts,
        "omissions": OMITTED, "source_digest": record["source_digest"],
        "registry_graphs": [n["id"] for n in record["nodes"]],
    }


if __name__ == "__main__":
    print(json.dumps(run(), indent=2, sort_keys=True))
