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
   revision. For this XXV format, the transcription is JSON with
   `measured[quantity].value` and `measured[quantity].u_2sigma`. Both
   fields are finite numbers and uncertainty must be nonnegative.
   Use this format only when the source supports those semantics.
   Keep the full scientific rationale, independent source
   review and fail-capable decision rule with these pins.
3. Publish the receipt later. The registry entry retains its ID,
   optional tier and evidence path and now includes `prereg_commit`
   (full SHA), `evidence_sha256` and `outcome` (PASS or FAIL). The
   receipt carries `holdout_id`, `verdict`, same tier,
   `preregistration_path`, `preregistration_sha256`, `runner_path`,
   runner and model digests, measured pins, measured value and uncertainty,
   verdict rule, `controls_all_as_expected` and ordered controls.
   Both measured numbers must match the frozen row in value and parsed
   numeric type. Each control declares nonblank strings for `name`,
   `kind` and `expected`. It reports the expected outcome unchanged
   and sets `as_expected` true. All names must be distinct.
4. Evaluate from full Git history. The supplied registry bytes must match
   the run commit to grant PASS. The preregistration strictly precedes
   the run and every addition of the evidence path. At each addition,
   the receipt must match the published bytes and the rules, runner and
   transcription must still match the frozen bytes. Later revisions
   of those inputs do not change the original experiment.
5. A verified FAIL takes precedence over a sibling PASS. Before
   granting PASS, scan only revisions changing this registry path,
   including merged branches. Every earlier qualified ID must still
   be qualified with its tier and evidence path intact. Settled outcomes,
   preregistration commits and evidence hashes must also agree. Even
   a PENDING study cannot silently vanish or conceal deleted evidence.
   Unreadable history, missing registrations and rewritten outcomes
   invalidate the registry. This check does not run for a lane that
   already has no qualifying PASS.

The additional fields, including the runner path in the receipt,
apply to future qualified records. The historical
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

## Follow-up review of PR #189

A second adversarial pass used
`c521e519f4a9a7250e865c438eec35e257d54830` as the baseline. New
disposable Git histories cover committed omissions, demotions, an
unreported negative study, evidence deletion and verdict reversal,
a merge discarding a negative branch, absent history, malformed
control fields, publication-time source substitution and disagreement
with frozen measurements. The clean control also permits later
development of the runner.

Use the tests from this revision in a full checkout of the baseline,
keeping the original implementation. Run the same status command above.
For the patched implementation also include the XXV runner tests.

```sh
python -m pytest -q -p no:cacheprovider --tb=short experiments/sandbox_foundation/tests/test_xxv_science_status.py experiments/sandbox_foundation/tests/test_xxv_holdout_runner.py
```

On CPython 3.12.14, the [baseline run](history-red.txt) exited 1 with
23 false PASS results and 39 passing tests. The [updated run](history-green.txt)
exited 0 with all 62 status and 20 runner tests passing. Neither
run skipped tests. The source SHA-256 digests for this comparison are

```text
820cf1671ae8794858bc0f7daa0df580d7ccabc71a21eb4cb2b445879af86c3e  experiments/sandbox_foundation/science/status_record.py
2d1596f7ba1ea8968edfc0e24c9d860fe422271696e09580e2092dca39f5b6b4  experiments/sandbox_foundation/tests/test_xxv_science_status.py
```
