"""Verify v1.6.0 controls, the merged correction, and v1.6.1 from an isolated wheel."""

import copy
import hashlib
import json
import sys
import zipfile
from pathlib import Path

import smartchem
from smartchem.service import load_response, response_to_payload
from smartchem.verification import VerificationPolicy


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def encoded(obj):
    return json.dumps(obj, sort_keys=True, allow_nan=False, separators=(",", ":"))


def matches(record, expected, exact):
    policy = VerificationPolicy(
        expected_request_digest=expected,
        require_canonical_transport=True,
        require_reexecution=exact,
    )
    verified = load_response(record, policy)
    require(verified.receipt.satisfies(policy), "weak verification")
    require(encoded(response_to_payload(verified.response)) == encoded(record), "wire changed")


def refusal(record, expected, exact, reason):
    try:
        matches(record, expected, exact)
    except ValueError as exc:
        if reason not in str(exc):
            raise
    else:
        raise ValueError("unexpected admission")


def main():
    package = Path(smartchem.__file__).resolve().parent
    require("site-packages" in package.parts and package.is_relative_to(sys.prefix), "wrong import")
    require(smartchem.__version__ == "1.6.1", "expected 1.6.1")
    artifacts, release, base, candidate = map(Path, sys.argv[1:])
    (wheel,) = artifacts.glob("*.whl")
    sha = hashlib.sha256(wheel.read_bytes()).hexdigest()
    require(f"{sha}  {wheel.name}" in (artifacts / "SHA256SUMS").read_text().splitlines(), "hash")
    with zipfile.ZipFile(wheel) as archive:
        for entry in archive.namelist():
            if entry.startswith("smartchem/") and entry.endswith(".py"):
                local = (package.parent / entry).resolve()
                require(local.is_relative_to(package) and local.read_bytes() == archive.read(entry), entry)
    a, b, c = (json.loads(p.read_bytes()) for p in (release, base, candidate))
    require(a["sha"] == "ac8bdde03893da8522efba04929da3fe29aa62a1", "wrong release")
    require(b["sha"] == "779337cc65cc06e22c1f51daa4df72d40d72c51f", "wrong main")
    require(c["sha"] == json.loads((artifacts / "release_manifest.json").read_text())["commit"], "source")
    keys = {"acetal", "alkyl", "ether", "mixed acyl", "reversed caps", "undercoordinated"}
    require(all(set(side["rows"]) == keys for side in (a, b, c)), "case mismatch")
    print("Source", c["sha"], "wheel", sha)
    for name in sorted(keys):
        old, merged, fresh = (side["rows"][name] for side in (a, b, c))
        pin = fresh["request"]
        for field in ("request", "search_status", "route"):
            require(old[field] == merged[field] == fresh[field], field)
        genuine = name in ("alkyl", "ether")
        require(old["tier"] == "REACTION_VOUCHED", name)
        require(fresh["tier"] == ("REACTION_VOUCHED" if genuine else "FORMAL_CANDIDATE"), name)
        upgraded = copy.deepcopy(merged)
        body = upgraded["wire"]
        require(body["compilation_ir"]["tool_version"] == "1.6.0", name)
        body["compilation_ir"]["tool_version"] = "1.6.1"
        require(body["result_digest"] != fresh["wire"]["result_digest"], name)
        body["result_digest"] = fresh["wire"]["result_digest"]
        require(encoded(upgraded) == encoded(fresh), "unexpected version delta")
        matches(fresh["wire"], pin, True)
        matches(merged["wire"], pin, False)
        refusal(merged["wire"], pin, True, "result_digest")
        if genuine:
            matches(old["wire"], pin, False)
            refusal(old["wire"], pin, True, "result_digest")
            verdict = "old canonical accepted, cross-version exact replay refused"
        else:
            for exact in (False, True):
                refusal(old["wire"], pin, exact, "readiness")
            verdict = "old stale readiness refused under both policies"
        print(name, "fresh exact replay passed,", verdict)


if __name__ == "__main__":
    main()
