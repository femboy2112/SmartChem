"""Public-frontier regressions and ADV-2 reaction-recognition controls."""
from dataclasses import replace

import pytest

from experiments.principia_reach_xxvi import DAG, LINEAR, MASKED, POSITIVE, probe
from smartchem.diels_alder import _DA_CENTER
from smartchem.experiment.reaction_type_oracle import recognize_reaction_type_outcome
from smartchem.experiment.step import ExperimentStep
from smartchem.service import build_recompile_request, run_compilation
from smartchem.smiles import parse_smiles


@pytest.mark.parametrize("grammar", (LINEAR, DAG))
@pytest.mark.parametrize("case", MASKED, ids=lambda case: case.label)
def test_masked_carbonyl_witness_is_emitted_and_blocked(case, grammar):
    row = probe(case, grammar)
    assert row["verdict"] == "WITNESS_EMITTED"
    assert len(row["witnesses"]) == 1
    (witness,) = row["witnesses"]
    assert witness["recognition"] is None
    assert not witness["recognizer_error"]
    assert witness["blocked"]
    assert not witness["admitted"]
    if grammar is LINEAR:
        assert witness["ranked_readiness"] == "FORMAL_CANDIDATE"


@pytest.mark.parametrize("case", POSITIVE, ids=lambda case: case.label)
def test_genuine_ether_frontier_witness_remains_vouched(case):
    row = probe(case)
    (witness,) = row["witnesses"]
    assert "etherification" in witness["recognition"]
    assert not witness["blocked"]
    assert witness["ranked_readiness"] == "REACTION_VOUCHED"


def test_reach_distinguishes_bounded_absence_from_missing_search():
    null = probe(MASKED[0], arm="no-stock")
    limited = probe(MASKED[0], arm="truncation", cut_budget=1)
    assert null["verdict"] == "ABSENT_WITHIN_BOUNDS"
    assert limited["verdict"] == "UNRESOLVED"
    assert limited["receipt"]["status"] == "PARTIAL_CUT_BUDGET"
    assert not limited["receipt"]["cut_enumeration_complete"]


_ADV = (
    ("mixed acyl phosphate", "CC(=O)OP(=O)(O)O", ("CC(=O)O", "OP(=O)(O)O"), "O", None),
    ("mixed acyl phosphate at a centre with a spectator alkyl ester",
     "CC(=O)OP(=O)(OC)O", ("CC(=O)O", "COP(=O)(O)O"), "O", None),
    ("phosphonate centre", "COP(C)(=O)O", ("CO", "CP(=O)(O)O"), "O", None),
    ("masked carbinol", "COCOP(=O)(O)O", ("COCO", "OP(=O)(O)O"), "O", None),
    ("radical carbinol", "[CH2]OP(=O)(O)O", ("[CH2]O", "OP(=O)(O)O"), "O", None),
    ("aryl phosphate scope", "O=P(O)(O)Oc1ccccc1", ("Oc1ccccc1", "OP(=O)(O)O"), "O", None),
    ("genuine phosphate at a partially esterified centre",
     "CC(C)OP(=O)(OC)O", ("CC(C)O", "COP(=O)(O)O"), "O", "oxoacid ester"),
    ("genuine phosphate with a remote ether",
     "COCCOP(=O)(O)O", ("COCCO", "OP(=O)(O)O"), "O", "oxoacid ester"),
    ("activated O-acyl positive", "CC(=O)OCC", ("CC(=O)Cl", "CCO"), "Cl", "activated acyl"),
    ("activated N-acyl positive", "CC(=O)NCC", ("CC(=O)Cl", "CCN"), "Cl", "activated acyl"),
    ("activated O-acyl mixed sulfonic anhydride",
     "CC(=O)OS(=O)(=O)C", ("CC(=O)Cl", "CS(=O)(=O)O"), "Cl", None),
    ("activated O-acyl mixed carboxylic anhydride",
     "CC(=O)OC(=O)C", ("CC(=O)Cl", "CC(=O)O"), "Cl", None),
    ("activated O-acyl oxime", "CC(=O)ON=CC", ("CC(=O)Cl", "ON=CC"), "Cl", None),
    ("sulfonyl mixed carboxylic anhydride",
     "CC(=O)OS(=O)(=O)C", ("CS(=O)(=O)Cl", "CC(=O)O"), "Cl", None),
    ("sulfonyl aryl oxygen", "CS(=O)(=O)Oc1ccccc1", ("CS(=O)(=O)Cl", "Oc1ccccc1"), "Cl", None),
    ("sulfonate with spectator ester", "COS(=O)(=O)CCOS(=O)(=O)C",
     ("COS(=O)(=O)CCO", "CS(=O)(=O)Cl"), "Cl", "sulfonate-ester"),
)


@pytest.mark.parametrize("label,target,reactants,coproduct,expected", _ADV, ids=[row[0] for row in _ADV])
def test_adv2_narrow_recognizer_contract(label, target, reactants, coproduct, expected):
    product = parse_smiles(target)
    step = ExperimentStep.assembling(
        product, tuple(parse_smiles(s) for s in reactants), (product, parse_smiles(coproduct)), reagents=(),
    )
    out = recognize_reaction_type_outcome(step)
    assert not out.is_internal_error, label
    if expected is None:
        assert out.reaction_class is None, label
    else:
        assert expected in out.reaction_class, label
    # Caller annotations are irrelevant to both null and positive cases.
    assert recognize_reaction_type_outcome(replace(step, reaction_center=_DA_CENTER)) == out


def test_adv2_unchanged_water_cannot_be_declared_consumed_in_single_event():
    phosphate, alcohol, acid, water = map(parse_smiles, ("CCOP(=O)(O)O", "CCO", "OP(=O)(O)O", "O"))
    spectator = ExperimentStep.assembling(phosphate, (alcohol, acid, water), (phosphate, water, water), reagents=())
    out = recognize_reaction_type_outcome(spectator)
    assert not out.is_match and not out.is_internal_error


@pytest.mark.parametrize(
    "target,alcohol,expected",
    (("CC(=O)OP(=O)(O)O", "CC(=O)O", "FORMAL_CANDIDATE"),
     ("CCOP(=O)(O)O", "CCO", "REACTION_VOUCHED")),
)
def test_adv2_public_frontier_has_same_structural_scope(target, alcohol, expected):
    req = build_recompile_request(
        f"smiles:{target}", stock_materials=(f"smiles:{alcohol}", "smiles:OP(=O)(O)O"),
        commodities_enabled=False, max_depth=1,
    )
    response = run_compilation(req)
    assert response.search_space_status == "COMPLETE_CANDIDATE_SET"
    (candidate,) = response.compilation_ir.candidates
    (dossier,) = response.ranked_route_dossiers
    assert dossier.route_digest == candidate.candidate_digest
    assert dossier.readiness_tier == expected
