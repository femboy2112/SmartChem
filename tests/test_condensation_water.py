"""Class-local water controls, including warm recognition after a valid step."""
from dataclasses import replace

import pytest

from smartchem.category import Bond, Molecule
from smartchem.experiment.reaction_type_oracle import recognize_reaction_type_outcome
from smartchem.experiment.step import ExperimentStep
from smartchem.smiles import parse_smiles

# The R58 and R63 predicates count non-water participants and net water.
# The remaining classes require exactly one water product and none consumed.
CASES = [
    ("etherification", ("CO", "CCO"), "COCC", True),
    ("acyl condensation", ("CO", "CC(=O)O"), "COC(=O)C", True),
    ("N-alkylation", ("CO", "N"), "CN", True),
    ("oxoacid ester", ("CCO", "OP(=O)(O)O"), "CCOP(=O)(O)O", False),
    ("imine condensation", ("CC=O", "CN"), "CC=NC", False),
    ("lactonization", ("OCCCC(=O)O",), "O=C1CCCO1", False),
]


def _check(step, expected):
    result = recognize_reaction_type_outcome(step)
    assert not result.faults
    if expected:
        assert result.is_match and expected in result.reaction_class
    else:
        assert not result.is_match


@pytest.mark.parametrize("label,left,right,net_water_rule", CASES, ids=[c[0] for c in CASES])
def test_only_structural_water_can_witness_a_condensation(label, left, right, net_water_rule):
    water = parse_smiles("O")
    fake = Molecule(("H", "H", "O"), frozenset({Bond(0, 1, 1), Bond(1, 2, 1)}))
    target = parse_smiles(right)
    reactants = tuple(map(parse_smiles, left))
    step = ExperimentStep.assembling(target, reactants, (water, target))
    _check(step, label)
    # A genuine unchanged water is still lawful under a net-water contract.
    wet = replace(step, reactants=(*reactants, water), products=(target, water, water))
    _check(wet, label if net_water_rule else None)
    _check(replace(step, products=(target, fake)), None)
    _check(replace(wet, reactants=(*reactants, fake)), None)
    _check(replace(wet, products=(target, fake, water)), None)
    _check(step, label)
