"""Distinguish oxoacid recognition from oxygen-neighbour and bond-sum lookalikes."""
import pytest

from smartchem.experiment.reaction_type_oracle import recognize_reaction_type_outcome
from smartchem.experiment.step import ExperimentStep
from smartchem.service import build_recompile_request, run_compilation
from smartchem.smiles import parse_smiles


@pytest.mark.parametrize(
    "alcohol,acid,match",
    [
        # All three N sites below have bond sum five. Only the nitro drawing
        # has two terminal oxo groups and a third, single-bonded neighbour.
        ("OCCN(C)(C)(C)C", "OP(=O)(O)O", False),
        ("OCCN(=C)=C", "OP(=O)(O)O", False),
        ("OCCN(=O)=O", "OP(=O)(O)O", True),
        ("OCC[N+](=O)[O-]", "OP(=O)(O)O", True),
        # Same newly formed O–P linkage, same first oxygen shell. The other
        # P ligands distinguish orthophosphate from a peroxy acid or anhydride.
        ("OCC", "OP(=O)(O)OO", False),
        ("OCC", "OP(=O)(O)ON", False),
        ("OCC", "OP(=O)(O)OP(=O)(O)O", False),
        ("OCC", "OP(=O)(O)OC(C)=O", False),
        ("OCC", "OP(=O)(O)OC(C)=S", False),
        ("OCC", "OP(=O)(O)OC", True),
        ("OCC", "OP(=O)(OC)OCC", True),
        ("OCC", "OP(=O)(O)Oc1ccccc1", True),
        # A remote carbonyl separated from the ligand oxygen by CH2 is fine.
        ("OCC", "OP(=O)(O)OCC(C)=O", True),
    ],
)
def test_oxoacid_coordination_scope(alcohol, acid, match):
    # Independent fixed endpoint construction. No census or scission helper.
    water, left, right = map(parse_smiles, ("O", alcohol, acid))
    ester = parse_smiles("CC" + acid if alcohol == "OCC" else f"O=P(O)(O){alcohol}")
    step = ExperimentStep.assembling(ester, (left, right), (water, ester))
    outcome = recognize_reaction_type_outcome(step)
    assert not outcome.faults
    assert outcome.is_match is match
    if match:
        assert "oxoacid ester" in outcome.reaction_class


@pytest.mark.parametrize(
    "target,stock,route",
    [
        ("O=P(O)(O)OCCN(C)(C)(C)C", ("OCCN(C)(C)(C)C", "OP(=O)(O)O"),
         "fd47db0cd86522ebe13ed44c69e721078bdd911467a45935b1df7a393c52bbc6"),
        ("CCOP(=O)(O)OO", ("CCO", "OP(=O)(O)OO"),
         "beee443aea29ea5388f79bfababee2aa6c6d24f1f999445c80fb877d1eb083e0"),
    ],
)
def test_released_oxoacid_lookalikes_lose_only_the_positive_verdict(target, stock, route):
    req = build_recompile_request(
        "smiles:" + target, stock_materials=tuple("smiles:" + s for s in stock),
        commodities_enabled=False, max_depth=1,
    )
    response = run_compilation(req)
    assert response.search_space_status == "COMPLETE_CANDIDATE_SET"
    (dossier,) = response.ranked_route_dossiers
    assert dossier.route_digest == route
    assert dossier.readiness_tier == "FORMAL_CANDIDATE"
