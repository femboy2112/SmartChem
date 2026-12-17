"""Explicit-H oxoacid valence controls, including nonlocal nitro spectators."""
import pytest

from smartchem.experiment.reaction_type_oracle import recognize_reaction_type_outcome
from smartchem.experiment.step import ExperimentStep
from smartchem.service import build_recompile_request, run_compilation
from smartchem.smiles import parse_smiles


@pytest.mark.parametrize(
    "alcohol,acid,match",
    [
        ("CCO", "OP(=O)(O)[O]", False),
        ("[CH2]CO", "OP(=O)(O)O", False),
        ("[CH2]CO", "O[N+](=O)[O-]", False),
        ("OCCO[N+](=O)[O-]", "OP(=O)(O)O", True),
        ("OCCON(=O)=O", "OP(=O)(O)O", True),
        ("OCC[N+](=O)[O-]", "OP(=O)(O)O", True),
        ("OCCO[N+](=O)[O-]", "O[N+](=O)[O-]", True),
        ("CCO", "OP(=O)(OC)OC", True),
    ],
)
def test_only_supported_valences_on_oxoacid_witness(alcohol, acid, match):
    # Write the product independently of any capped-scission implementation.
    target = f"O=P(O)(O){alcohol}" if alcohol.startswith("O") else f"{alcohol}{acid[1:]}"
    if alcohol.startswith("O") and acid.startswith("O["):
        target = f"[O-][N+](=O){alcohol}"
    ester, left, right, water = map(parse_smiles, (target, alcohol, acid, "O"))
    step = ExperimentStep.assembling(ester, (left, right), (ester, water), reagents=())
    outcome = recognize_reaction_type_outcome(step)
    assert not outcome.faults
    assert outcome.is_match is match
    if match:
        assert "oxoacid ester" in outcome.reaction_class


def test_terminal_undercoordinated_oxygen_is_not_a_phosphate_witness():
    req = build_recompile_request(
        "smiles:CCOP(=O)(O)[O]", stock_materials=("smiles:CCO", "smiles:OP(=O)(O)[O]"),
        commodities_enabled=False, max_depth=1,
    )
    response = run_compilation(req)
    assert response.search_space_status == "COMPLETE_CANDIDATE_SET"
    (dossier,) = response.ranked_route_dossiers
    assert dossier.route_digest == "6ab1180ba3c4b199c7813d4ee5531dc3c75755268d5a2e8baa2c2a0d24c44af9"
    assert dossier.readiness_tier == "FORMAL_CANDIDATE"
