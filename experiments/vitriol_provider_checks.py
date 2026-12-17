"""Independent admission predicates for the finite formal addition relation.

Indices refer to the written graphs with filled H at the end. The literal
specification here has no graph parser, producer rule table or search index.
"""
from __future__ import annotations

from collections import Counter

from .principia.carrier import GraphTransport, MarkedMolecule


def check_molecule(name: str, molecule: MarkedMolecule) -> None:
    """Verify the localized graph and the exact ligand order of this spelling."""
    label = 18 if name.endswith("18") else None
    directions, centres = (), ()
    if name == "fumarate":
        symbols, charges, isotopes = "OCOCCCOOHH", {0: -1, 7: -1}, {}
        single = [(0, 1), (1, 3), (3, 8), (4, 9), (4, 5), (5, 7)]
        double = [(1, 2), (3, 4), (5, 6)]
        directions = ((1, 3, True), (4, 5, True))  # E
    elif name in ("water", "water18"):
        symbols, charges, isotopes = "OHH", {}, {0: label}
        single, double = [(0, 1), (0, 2)], []
    elif name in ("S", "R", "S18", "R18"):
        symbols, charges, isotopes = "OCOCOCCOOHHHH", {0: -1, 8: -1}, {4: label}
        single = [(0, 1), (1, 3), (3, 4), (3, 5), (3, 9), (4, 10),
                  (5, 6), (5, 11), (5, 12), (6, 8)]
        double = [(1, 2), (6, 7)]
        # Priorities in this domain are O, carboxyl C, methylene C, H.
        # Written ligand priorities [2, 4, 1, 3] have odd parity.
        centres = ((3, 2 if name[0] == "S" else 1, (1, 9, 4, 5)),)
    else:
        raise ValueError("outside the formal addition domain")
    atoms = [(a.element, a.charge, a.isotope, a.aromatic_spelling) for a in molecule.atoms]
    expect = [(s, charges.get(i, 0), isotopes.get(i), False) for i, s in enumerate(symbols)]
    bonds = {(b.i, b.j): b.order for b in molecule.bonds}
    if (atoms != expect or bonds != {**dict.fromkeys(single, 1), **dict.fromkeys(double, 2)}
            or molecule.directions != directions or molecule.tetrahedral != centres):
        raise ValueError(f"incorrect atoms, bonds or configuration for {name}")


def incidence(mark: str) -> tuple[tuple[str, ...], tuple[str, ...]]:
    """Interpret one word letter independently of the producer registry."""
    location, symbol = mark.split("/")
    if location not in ("A", "B") or symbol not in ("S", "R", "S18", "R18", "move", "move18"):
        raise ValueError("unsupported formal mark")
    water = "/water18" if symbol.endswith("18") else "/water"
    if symbol.startswith("move"):
        other = "B" if location == "A" else "A"
        return (location + water,), (other + water,)
    return (location + "/fumarate", location + water), (mark,)


def check_map(mark: str, inputs: tuple, outputs: tuple, witness: GraphTransport) -> tuple[int, ...]:
    """Recover the incoming index for every outgoing atom by chemical role."""
    if (inputs, outputs) != incidence(mark):
        raise ValueError("incorrect location or material incidence")
    # Output C1..C4 skeleton retains both carboxylates. OH is water O and
    # its first H. The last H in the product is the second water H.
    incoming = (0, 1, 2, 3, 10, 4, 5, 6, 7, 8, 11, 9, 12) if len(inputs) == 2 else (0, 1, 2)
    if (len(witness.atom_map) != len(incoming)
            or any(witness.atom_map[i] != j for j, i in enumerate(incoming))
            or any(witness.charge_shifts)):
        raise ValueError("incorrect atom lineage or local charge change")
    return incoming


def check_prefixes(marks: tuple[str, ...], frames: list[dict], required: dict, change: dict) -> None:
    """Recover joint demand from prefix minima without using a history object."""
    delta, need = Counter(), Counter()
    stock = Counter(frames[0])
    for mark, frame in zip(marks, frames[1:], strict=True):
        inputs, outputs = incidence(mark)
        delta.subtract(inputs)
        stock.subtract(inputs)
        need |= -delta
        if any(n < 0 for n in stock.values()):
            raise ValueError("negative inventory at an intermediate withdrawal")
        stock.update(outputs)
        delta.update(outputs)
        if dict(+stock) != frame:
            raise ValueError("incorrect intermediate inventory")
    if dict(need) != required or {k: n for k, n in delta.items() if n} != change:
        raise ValueError("incorrect joint prefix interface")
