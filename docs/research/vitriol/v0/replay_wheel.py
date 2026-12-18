"""Independent consumer check, outside both source and build directories."""
import hashlib
import json
import sys
import zipfile
from pathlib import Path

import smartchem
from smartchem.service import load_response, response_to_payload
from smartchem.verification import VerificationPolicy

package = Path(smartchem.__file__).resolve().parent
if "site-packages" not in package.parts or not package.is_relative_to(sys.prefix):
    raise RuntimeError("Expected isolated wheel")
artifacts, release, candidate = map(Path, sys.argv[1:])
wheel, = artifacts.glob("*.whl")
wheel_sha = hashlib.sha256(wheel.read_bytes()).hexdigest()
if f"{wheel_sha}  {wheel.name}" not in (artifacts / "SHA256SUMS").read_text().splitlines():
    raise ValueError("Artifact SHA mismatch")
with zipfile.ZipFile(wheel) as archive:
    for entry in archive.namelist():
        if entry.startswith("smartchem/") and entry.endswith(".py"):
            local = (package.parent / entry).resolve()
            if not local.is_relative_to(package) or local.read_bytes() != archive.read(entry):
                raise RuntimeError(f"Installed module differs from wheel: {entry}")
before, after = (json.loads(p.read_bytes())["rows"] for p in (release, candidate))
if set(before) != set(after) or len(after) != 6:
    raise ValueError("Expected the six paired cases")
for label in after:
    fresh, old = after[label], before[label]
    policy = VerificationPolicy(require_canonical_transport=True, require_reexecution=True,
                                expected_request_digest=fresh["request"])
    verified = load_response(fresh["wire"], policy)
    if not verified.receipt.satisfies(policy) or response_to_payload(verified.response) != fresh["wire"]:
        raise RuntimeError(label)
    try:
        verified = load_response(old["wire"], policy)
    except ValueError as exc:
        if label in ("ether", "alkyl") or "readiness" not in str(exc):
            raise
        verdict = "stale readiness refused"
    else:
        if label not in ("ether", "alkyl") or not verified.receipt.satisfies(policy):
            raise RuntimeError(label)
        verdict = "verified old wire"
    print(label, "new wire verified and equal", verdict)
print(json.loads((artifacts / "release_manifest.json").read_text())["commit"], wheel_sha)
