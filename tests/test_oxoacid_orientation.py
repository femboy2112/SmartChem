"""A cut at an alkyl O–Z locus is necessary but insufficient for #111.

Water contributes H to the alcohol oxygen and OH to the acid centre.
Swapping the caps instead gives an O–O and a Z–H bond. The two histories
are element- and valence-balanced and share exactly the same products.
"""
from dataclasses import replace

import pytest

from smartchem.category import Bond, Molecule
from smartchem.experiment.reaction_type_oracle import recognize_reaction_type_outcome
from smartchem.experiment.step import ExperimentStep
from smartchem.service import (
    build_recompile_request,
    load_response,
    response_to_payload,
    run_compilation,
)
from smartchem.smiles import parse_smiles
from smartchem.verification import VerificationPolicy


@pytest.mark.parametrize(
    "target,acid,wrong_cap",
    [
        ("CCOP(=O)(O)O", "OP(=O)(O)O", "[PH](=O)(O)O"),
        ("CCOP(=O)(OC)O", "OP(=O)(OC)O", "[PH](=O)(OC)O"),
        ("CCO[N+](=O)[O-]", "O[N+](=O)[O-]", "[NH+](=O)[O-]"),
        ("CCON(=O)=O", "ON(=O)=O", "[NH](=O)=O"),
    ],
)
def test_only_alcohol_acid_orientation_can_match(target, acid, wrong_cap):
    ester = parse_smiles(target)
    products = (parse_smiles("O"), ester)
    alcohol = (parse_smiles(acid), parse_smiles("CCO"))
    reversed_caps = (parse_smiles(wrong_cap), parse_smiles("CCOO"))
    positive = ExperimentStep.assembling(ester, alcohol, products, reagents=())
    outcome = recognize_reaction_type_outcome(positive)
    assert not outcome.is_internal_error and "oxoacid ester" in outcome.reaction_class
    for pair in (reversed_caps, reversed_caps[::-1]):
        outcome = recognize_reaction_type_outcome(replace(positive, reactants=pair))
        assert not outcome.is_internal_error and not outcome.is_match


def test_coproduct_needs_water_connectivity():
    ester, alcohol, acid = map(parse_smiles, ("CCOP(=O)(O)O", "CCO", "OP(=O)(O)O"))
    # A neutral H2O formula with an H–H–O path is a malformed coproduct.
    fake_water = Molecule(("H", "H", "O"), frozenset({Bond(0, 1, 1), Bond(1, 2, 1)}))
    step = ExperimentStep.assembling(ester, (alcohol, acid), (ester, fake_water), reagents=())
    outcome = recognize_reaction_type_outcome(step)
    assert not outcome.is_internal_error and not outcome.is_match


@pytest.mark.parametrize(
    "stock,digest,readiness",
    [
        (("CCOO", "[PH](=O)(O)O"), "7dad46dccbfaefa70c41c27f224cebfddd411d7e9d88fae9be4959b9785e34a1", "FORMAL_CANDIDATE"),
        (("CCO", "OP(=O)(O)O"), "1e35e9374412cb7c24930828d8348d2a879d01b319143aed3311bda2b43e037c", "REACTION_VOUCHED"),
    ],
)
def test_public_replay_keeps_released_candidate_identity(stock, digest, readiness):
    req = build_recompile_request(
        "smiles:CCOP(=O)(O)O", stock_materials=tuple(f"smiles:{s}" for s in stock),
        commodities_enabled=False, max_depth=1,
    )
    response = run_compilation(req)
    policy = VerificationPolicy(
        require_reexecution=True, require_canonical_transport=True, expected_request_digest=req.semantic_digest,
    )
    verified = load_response(response_to_payload(response), policy)
    assert verified.receipt.satisfies(policy)
    assert verified.response.search_space_status == "COMPLETE_CANDIDATE_SET"
    (dossier,) = verified.response.ranked_route_dossiers
    assert dossier.route_digest == digest
    assert dossier.readiness_tier == readiness
