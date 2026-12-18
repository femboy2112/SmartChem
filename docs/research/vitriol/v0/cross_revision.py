"""Run from each pinned checkout with PYTHONPATH=. See README for commands."""
import hashlib
import json
import subprocess
import sys
from pathlib import Path

import smartchem
from smartchem.service import (
    build_recompile_request,
    load_response,
    response_to_payload,
    run_compilation,
)
from smartchem.verification import VerificationPolicy

# The class labels are fixture decisions, independent of search and recognition.
CASES = {
    "acetal": ("COCOC", "COCO", "CO", False),
    "ether": ("COCC", "CO", "CCO", True),
    "mixed acyl": ("CC(=O)OP(=O)(O)O", "CC(=O)O", "OP(=O)(O)O", False),
    "undercoordinated": ("CCOP(=O)(O)[O]", "CCO", "OP(=O)(O)[O]", False),
    "reversed caps": ("CCOP(=O)(O)O", "CCOO", "[PH](=O)(O)O", False),
    "alkyl": ("CCOP(=O)(O)O", "CCO", "OP(=O)(O)O", True),
}
VOUCH = "REACTION_VOUCHED"
FORMAL = "FORMAL_CANDIDATE"


def revision():
    root = Path(smartchem.__file__).resolve().parents[1]
    if root != Path.cwd() or subprocess.call(["git", "diff", "--quiet", "HEAD", "--", "smartchem"]):
        raise RuntimeError("Expected an unmodified SmartChem import from the current checkout")
    return subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip()


def snapshot():
    sha = revision()
    results = {}
    for name, (target, left, right, _) in CASES.items():
        req = build_recompile_request(
            "smiles:" + target, stock_materials=("smiles:" + left, "smiles:" + right),
            commodities_enabled=False, max_depth=1,
        )
        policy = VerificationPolicy(
            expected_request_digest=req.semantic_digest, require_reexecution=True, require_canonical_transport=True,
        )
        wire = response_to_payload(run_compilation(req))
        loaded = load_response(wire, policy)
        (dossier,) = loaded.response.ranked_route_dossiers
        status = loaded.response.search_space_status
        expected = "PARTIAL_CANDIDATE_SET" if name == "ether" else "COMPLETE_CANDIDATE_SET"
        if not loaded.receipt.satisfies(policy) or status != expected:
            raise RuntimeError(f"Unverified result or unexpected search status for {name}")
        results[name] = {
            "search_status": status, "request": req.semantic_digest, "route": dossier.route_digest,
            "tier": dossier.readiness_tier, "wire": wire,
        }
    return {"sha": sha, "rows": results}


def compare(paths):
    old, fixed = (json.loads(path.read_bytes()) for path in paths)
    if old["sha"] != "ac8bdde03893da8522efba04929da3fe29aa62a1" or fixed["sha"] != revision():
        raise ValueError("Expected the released snapshot and the current candidate checkout")
    summary = {}
    for name, (*_, genuine) in CASES.items():
        a, b = old["rows"][name], fixed["rows"][name]
        if a["tier"] != VOUCH or b["tier"] != (VOUCH if genuine else FORMAL):
            raise ValueError(f"Unexpected readiness for {name}")
        if (a["request"], a["route"]) != (b["request"], b["route"]):
            raise ValueError(f"Identity drift for {name}")
        if a["wire"]["compilation_ir"] != b["wire"]["compilation_ir"] or (a["wire"] == b["wire"]) != genuine:
            raise ValueError(f"Unexpected wire delta for {name}")
        policy = VerificationPolicy(
            expected_request_digest=b["request"], require_reexecution=True, require_canonical_transport=True,
        )
        if not load_response(b["wire"], policy).receipt.satisfies(policy):
            raise ValueError(f"Unverified fixed response for {name}")
        try:
            verified = load_response(a["wire"], policy)
        except ValueError as exc:
            if genuine or "readiness" not in str(exc):
                raise
            disposition = str(exc)
        else:
            if not genuine or not verified.receipt.satisfies(policy):
                raise ValueError(f"Accepted stale verdict or weak verification for {name}")
            disposition = "REEXECUTED"
        summary[name] = {
            "search_status": b["search_status"], "request": a["request"], "route": a["route"],
            "before": a["tier"], "after": b["tier"],
            "released_wire_load": disposition, "schema": b["wire"]["schema_version"],
        }
    return {
        "revisions": [old["sha"], fixed["sha"]], "sha256": [hashlib.sha256(p.read_bytes()).hexdigest() for p in paths],
        "cases": summary,
    }


if __name__ == "__main__":
    result = snapshot() if len(sys.argv) == 1 else compare([Path(p) for p in sys.argv[1:]])
    print(json.dumps(result, sort_keys=True, indent=2))
