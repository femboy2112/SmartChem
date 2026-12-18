"""#166. Require the original result and provenance bytes even when the live solver is unavailable."""

import hashlib
import json

import pytest

from experiments.sandbox_foundation.science import verify_hashes

BENCHMARKS = "experiments/sandbox_foundation/benchmarks"
# Independent inventory of required artifacts. Removing a pin must fail even
# if a new file takes its place and the aggregate pin count stays constant.
REQUIRED = (
    "carbonate_na_pair_s6/result_s6_na_pair_ablation.json",
    "carbonate_na_pair_s6/PREREGISTRATION.md",
    "carbonate_na_pair_s6/S6_NA_PAIR_ABLATION_NOTES.md",
    "carbonate_na_pair_s6/result_s6b_factorial.json",
    "carbonate_na_pair_s6/PREREGISTRATION_FACTORIAL.md",
    "carbonate_na_pair_s6/S6B_FACTORIAL_VERDICT.md",
    "pitzer_anomaly_xxiv/result_pitzer_anomaly_xxiv.json",
    "measured_buffers_xxiii/CONVENTION_BRIDGE_VERDICT.md",
)


@pytest.mark.parametrize("artifact", REQUIRED)
def test_required_reference_pin(artifact, tmp_path):
    relative = f"{BENCHMARKS}/{artifact}"
    pins = json.loads(verify_hashes.EXPECTED.read_bytes())["vendored"]
    assert relative in pins
    expected = {"vendored": {relative: pins[relative]}}

    def check():
        return verify_hashes.verify(expected, tmp_path, installed=False)["files"][0]

    # Only mutate a private copy. All eight artifacts belong to the
    # before/after checks and to the hosted science receipt.
    copy = tmp_path / relative
    copy.parent.mkdir(parents=True)
    assert check()["problem"] == "MISSING"
    data = (verify_hashes.REPO / relative).read_bytes()
    copy.write_bytes(data)
    assert check()["ok"]
    copy.write_bytes(bytes([data[0] ^ 1]) + data[1:])
    assert check()["problem"] == "SHA256_MISMATCH"


def test_pitzer_source_history_and_common_mode_caveat():
    # The XXIII note records the shared lineage. XXIV adds the attribution
    # and distinguishes the reproduced cells from the inferred fitting history.
    # Only section III-B is part of this check.
    text = (verify_hashes.REPO / "docs/research/OPERATION_XXIV_SOURCE_GROUNDING.md").read_bytes()
    start, stop = b"## III-B.", b"## III-C."
    assert text.count(start) == text.count(stop) == 1
    section = text[text.index(start):text.index(stop)]
    assert hashlib.sha256(section).hexdigest() == "cbae2cbde9777e2286f3c41fa78c231c5bcbb0d0646756b05bec2fd72623e7e6"
