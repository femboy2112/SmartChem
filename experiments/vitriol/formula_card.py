"""Composition only, for a small, case-sensitive subset of human formula syntax."""

from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path

from smartchem import contracts, decompiler, formula_expr
from smartchem.data import periodic_table
from smartchem.experiment import units

# CIAAW, Abridged Standard Atomic Weights 2024, columns Symbol and Element.
# See docs/research/vitriol/formula-card for the pinned source and cross-check.
_NAMES = {
    "H": "hydrogen", "He": "helium", "Li": "lithium", "Be": "beryllium",
    "B": "boron", "C": "carbon", "N": "nitrogen", "O": "oxygen",
    "F": "fluorine", "Ne": "neon", "Na": "sodium", "Mg": "magnesium",
    "Al": "aluminium", "Si": "silicon", "P": "phosphorus", "S": "sulfur",
    "Cl": "chlorine", "Ar": "argon", "K": "potassium", "Ca": "calcium",
    "Sc": "scandium", "Ti": "titanium", "V": "vanadium", "Cr": "chromium",
    "Mn": "manganese", "Fe": "iron", "Co": "cobalt", "Ni": "nickel",
    "Cu": "copper", "Zn": "zinc", "Ga": "gallium", "Ge": "germanium",
    "As": "arsenic", "Se": "selenium", "Br": "bromine", "Kr": "krypton",
    "Rb": "rubidium", "Sr": "strontium", "Y": "yttrium", "Zr": "zirconium",
    "Nb": "niobium", "Mo": "molybdenum", "Tc": "technetium", "Ru": "ruthenium",
    "Rh": "rhodium", "Pd": "palladium", "Ag": "silver", "Cd": "cadmium",
    "In": "indium", "Sn": "tin", "Sb": "antimony", "Te": "tellurium",
    "I": "iodine", "Xe": "xenon", "Cs": "caesium", "Ba": "barium",
    "La": "lanthanum", "Ce": "cerium", "Pr": "praseodymium", "Nd": "neodymium",
    "Pm": "promethium", "Sm": "samarium", "Eu": "europium", "Gd": "gadolinium",
    "Tb": "terbium", "Dy": "dysprosium", "Ho": "holmium", "Er": "erbium",
    "Tm": "thulium", "Yb": "ytterbium", "Lu": "lutetium", "Hf": "hafnium",
    "Ta": "tantalum", "W": "tungsten", "Re": "rhenium", "Os": "osmium",
    "Ir": "iridium", "Pt": "platinum", "Au": "gold", "Hg": "mercury",
    "Tl": "thallium", "Pb": "lead", "Bi": "bismuth", "Po": "polonium",
    "At": "astatine", "Rn": "radon", "Fr": "francium", "Ra": "radium",
    "Ac": "actinium", "Th": "thorium", "Pa": "protactinium", "U": "uranium",
    "Np": "neptunium", "Pu": "plutonium", "Am": "americium", "Cm": "curium",
    "Bk": "berkelium", "Cf": "californium", "Es": "einsteinium", "Fm": "fermium",
    "Md": "mendelevium", "No": "nobelium", "Lr": "lawrencium", "Rf": "rutherfordium",
    "Db": "dubnium", "Sg": "seaborgium", "Bh": "bohrium", "Hs": "hassium",
    "Mt": "meitnerium", "Ds": "darmstadtium", "Rg": "roentgenium", "Cn": "copernicium",
    "Nh": "nihonium", "Fl": "flerovium", "Mc": "moscovium", "Lv": "livermorium",
    "Ts": "tennessine", "Og": "oganesson",
}

_SUBSCRIPTS = "₀₁₂₃₄₅₆₇₈₉"
_FOLD = str.maketrans(_SUBSCRIPTS, "0123456789")


def source() -> str:
    """Pin the reader, parser, composition representation and atomic-weight source."""
    modules = (contracts, decompiler, formula_expr, units, periodic_table)
    pins = {m.__name__: hashlib.sha256(Path(m.__file__).read_bytes()).hexdigest() for m in modules}
    pins["formula_card"] = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    return hashlib.sha256(json.dumps(pins, sort_keys=True).encode("ascii")).hexdigest()


_IMPORTED = source()


def _spelling(text):
    if type(text) is not str or not 1 <= len(text) <= 80:
        return None
    text = text.strip(" ")
    if re.search(r"[0-9][₀-₉]|[₀-₉][0-9]", text):
        return None
    normalized = text.translate(_FOLD)
    if not re.fullmatch(r"[A-Za-z0-9()]+", normalized):
        return None
    # The production parser also recognizes charges, multiply specified
    # adducts and isotope aliases. Only one unadorned atom list is in scope.
    if re.search(r"(?<![0-9])0|[0-9]{5}|\([IVX]+\)", normalized):
        return None
    depth = 0
    for c in normalized:
        if c == "(":
            depth += 1
        elif c == ")":
            depth -= 1
        if not 0 <= depth <= 4:
            return None
    return normalized if depth == 0 else None


def read(text: object) -> dict | None:
    """Count atoms as written. Never identify a molecule or propose a reaction."""
    normalized = _spelling(text)
    if normalized is None:
        return None
    if source() != _IMPORTED:
        raise ValueError("Formula card source changed after import.")
    try:
        expr = formula_expr.parse_formula_expr(normalized)
        formula = expr.to_formula()
    except ValueError:
        return None
    if expr.normalized != normalized or expr.is_multi_component or formula.charge:
        return None
    atoms = dict(formula.counts)
    if (not atoms or sum(atoms.values()) > 9999
            or any(s not in _NAMES or s not in periodic_table.ATOMIC_NUMBER for s in atoms)):
        return None
    mass = units.molar_mass(atoms)
    # The repository's abridged table has at most four decimal places.
    # Remove binary addition artifacts. No isotopic or sample precision claim.
    return {
        "formula": normalized,
        "atoms": atoms,
        "names": {s: _NAMES[s] for s in atoms},
        "molar_mass_g_mol": None if mass is None else round(mass, 4),
    }
