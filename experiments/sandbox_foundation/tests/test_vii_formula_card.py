"""Bounded formula cards. The same atom counts can describe different substances."""

import re
from decimal import Decimal
from itertools import product

import pytest

from experiments.vitriol import formula_card


@pytest.mark.parametrize(("text", "atoms", "mass"), [
    ("C₆H₁₂O₆", {"C": 6, "H": 12, "O": 6}, 180.156),
    ("Ca(OH)2", {"Ca": 1, "O": 2, "H": 2}, 74.092),
    ("H2O", {"H": 2, "O": 1}, 18.015),
    ("CH3CH2OH", {"C": 2, "H": 6, "O": 1}, 46.069),
    ("CH3OCH3", {"C": 2, "H": 6, "O": 1}, 46.069),
    ("CO", {"C": 1, "O": 1}, 28.01),
    ("Co", {"Co": 1}, 58.933),
    ("(NH4)2SO4", {"N": 2, "H": 8, "S": 1, "O": 4}, 132.134),
    ("Tc", {"Tc": 1}, None),
    ("OgH", {"Og": 1, "H": 1}, None),
])
def test_composition_only(text, atoms, mass):
    result = formula_card.read(text)
    assert set(result) == {"formula", "atoms", "names", "molar_mass_g_mol"}
    assert result["formula"] == text.translate(str.maketrans("₀₁₂₃₄₅₆₇₈₉", "0123456789"))
    assert result["atoms"] == atoms
    assert set(result["names"]) == set(atoms)
    assert result["molar_mass_g_mol"] == mass


def test_immutable_names_and_exact_capitalization():
    names = formula_card.read("Ca(OH)₂")["names"]
    assert names == {"Ca": "calcium", "O": "oxygen", "H": "hydrogen"}
    names.clear()
    assert formula_card.read("Ca")["names"] == {"Ca": "calcium"}
    assert formula_card.read("CO")["names"] == {"C": "carbon", "O": "oxygen"}
    assert formula_card.read("Co")["names"] == {"Co": "cobalt"}


def test_nested_groups_by_direct_enumeration():
    for a, b, c in product(range(1, 5), repeat=3):
        # Independent expansion of the bracketed atom expression.
        atoms = "C" + (("H" * a + "O") * b + "C") * c
        got = formula_card.read(f"C((H{a}O){b}C){c}")
        assert got["atoms"] == {key: atoms.count(key) for key in "CHO"}
        mass = sum(Decimal({"C": "12.011", "H": "1.008", "O": "15.999"}[ch]) for ch in atoms)
        assert Decimal(str(got["molar_mass_g_mol"])) == mass


@pytest.mark.parametrize("text", [
    None, b"H2O", ["H2O"], {"H": 2}, 3, 1.0, True, object(), "", " ", "a", "h2o", "naCl",
    "H2 O", "O H", "H 2O", "H\nO", "H\x00O", "H\u200dO", "Н2О", "Ｈ２Ｏ", "H٢O",
    "1H", "2H2O", "¹³C", "[13C]", "(13C)", "C-13", "D2O", "T2O", "H₂⁺", "NH4+",
    "NH₄⁺", "SO4^2-", "Cl−", "Fe++", "Fe(III)+", "[OH-]", "CuSO4·5H2O", "H2O.NaCl",
    "B0.5", "C₁.₅", "C0", "C01", "(H)0002", "H₂1", "Na+", "NaCl(aq)", "Fe(III)", "Pb(IV)", "aqua", "Q",
    "Xx2", "Uuo", "H2O/CO2", "C+O", "A+B", "()", "H()", "(O", ")H(", "(H2)n",
    "SO4[OH]", "H2O*", "H2O;", "<img>", "C99999", "H5000C5000", "((H99)99)99",
    "(((((H)))))", "H"*81, "1"*100000,
])
def test_unsupported_has_no_partial_card(text):
    assert formula_card.read(text) is None


def test_resource_boundaries():
    assert formula_card.read("H" * 80)["atoms"] == {"H": 80}
    assert formula_card.read("((((H))))")["atoms"] == {"H": 1}
    assert formula_card.read("H9999")["atoms"] == {"H": 9999}
    assert formula_card.read("H10000") is None


def test_bound_source(monkeypatch):
    assert re.fullmatch(r"[0-9a-f]{64}", formula_card.source())
    monkeypatch.setattr(formula_card, "source", lambda: "0" * 64)
    with pytest.raises(ValueError, match="source"):
        formula_card.read("H2O")
