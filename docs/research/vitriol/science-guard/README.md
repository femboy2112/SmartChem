# Measured validation receipt checks

Baseline `b4209dd4e2e71fa907e9037be2da56263d3ff11c`. The original
`science/status_record.py` could return PASS from a working copy of the
registry with a verified FAIL removed. It also accepted a hash-matched
empty JSON object and a tier W preregistration relabelled as qualified.
The test uses a temporary Git history with synthetic receipts. It never
compares a model to real data.

## Contract for a new qualified entry

1. Commit a unique ID in the registry as qualified PENDING, with its
   repository-relative `evidence` and `preregistration_path`. Do this
   before producing the result. The containing SHA and evidence digest
   are unknown at this point. A PENDING entry cannot carry evidence.
2. At that same revision, commit the frozen rules JSON with
   `holdout_id`, `model_identity_digest`, `runner_path`, `runner_sha256`,
   `verdict_rule`, a nonempty ordered `controls` list and a `measured`
   object with `quantity`, `transcription_path`, `transcription_sha256`.
   The runner and measurement files must match the hashes at this
   revision. Keep the full scientific rationale, independent source
   review and fail-capable decision rule with these pins.
3. Publish the receipt later. The registry entry retains its ID,
   optional tier and evidence path and now includes `prereg_commit`
   (full SHA), `evidence_sha256` and `outcome` (PASS or FAIL). The
   receipt carries the XXV fields `holdout_id`, `verdict`, same tier,
   `preregistration_path`, `preregistration_sha256`, runner and model
   digests, measured pins, verdict rule, `controls_all_as_expected`
   and ordered controls. Each named control must agree on kind and
   expected outcome, report that outcome and set `as_expected` true.
4. Evaluate from full Git history. The supplied registry bytes must match
   the run commit to grant PASS. The preregistration strictly precedes
   the run and every addition of the evidence path. A verified FAIL
   still takes precedence over a PASS.

The new fields apply to future qualified records. The historical
Guidone record is unchanged, unqualified and tier W. Its measured
validation lane remains UNVERIFIED. This verifies agreement between
committed records. A reviewer still has to establish source independence,
audited model execution, completeness of the scientific register and
the correctness of the verdict by replay. A self-consistent fabricated
history would exceed this check's trust boundary.

## Reproduction

Run from the checkout root with development dependencies and Git.

```sh
python -m pytest -q -p no:cacheprovider --tb=short experiments/sandbox_foundation/tests/test_xxv_science_status.py
```

For the negative control use the same tests in an isolated baseline
checkout with its original `status_record.py`.

Both transcripts use the test file from `6e2620177b1b93c781a4cc45e94b667ddf4cc26a`
on CPython 3.12.14. [Baseline](red.txt) exited 1 with five failures,
including four false PASS cases and a stale PENDING entry.
[Patched](green.txt) ran at that commit and exited 0 with 38 passes.
Trailing spaces in pytest output are stripped. The science workflow
and full suite have separate gates.
