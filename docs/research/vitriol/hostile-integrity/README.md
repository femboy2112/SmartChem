# Review of evidence integrity at the PR heads

The two regression files exercise the statuses exported by
`experiments/sandbox_foundation/science/status_record.py`. Their verdicts
apply to evidence handling only. The temporary measurements, Git histories,
solver inventories and JUnit inputs convey no scientific qualification.

| Source under test | Input | Captured output | Result before fixes |
|---|---|---|---|
| #196 detached `9cc85c27d32a50db334a7852e7dbf04c4ae80b6f` | Original `challenge.py` | `red.txt` | 4 false passes, 1 positive control passed |
| Same #196 head | Two regression files | `regression-red.json` | 12 false passes, 3 positive controls passed |
| #189 archive `8539869085427916b2b2d388a0349cb96f58b27e` | Same two files | `regression-189-red.json` | 12 false passes, 3 positive controls passed |

The #189 tree came from `git archive` of the second parent of #196. The two
regressions use the fixture helpers, manifest and pin list in each tree.
Their SHA-256 hashes and source revision precede the raw pytest streams.
Each regression JSON file is an array of raw lines with their line endings,
so `''.join(json.loads(path.read_bytes()))` reproduces the exact stream
including pytest's trailing whitespace. The original challenge uses the archived #196 reference report and JUnit,
with a contradictory version and file row injected into an in-memory copy.
Its raw stream predates the expanded suite. The SHA-256 of the original
probe is `0a60969a949c79e0094dad07298cc993084eea13853458a9d2d92d78f5a874a5`.

## Discriminators

* A qualified result at one registered path changes from PASS to FAIL and
  back to byte-identical PASS before the registry settles. At both heads
  `verify_holdout_entry`'s evidence path checks considered only additions.
  The new test independently reads the committed failure from the temporary
  Git repository. The surviving receipt alone cannot discharge that failure.
* A weak tier declared in frozen rules disappears from both registry and
  report. Agreement between those two records cannot override the rules.
* A source transcription of `1.000000000000000001` differs from a receipt
  of `1.0`. Likewise uncertainty `-1e-400` is strictly negative even when a
  float parser produces negative zero. The unchanged pair `1.0`, `0.0`
  passes under the existing nonnegative uncertainty rule. This tests
  transcription fidelity and sign only.
* An aggregate success flag remains true during each individual mutation
  to an otherwise consistent report. Failures include the version flag,
  the version string, a failed file check, different bytes, a missing or
  duplicate pin, a substituted digest in both digest fields, and a row
  reporting a problem. The comparator must know the committed expected pins.
  Internal consistency alone cannot prove the solver ran.

## Replication

Use CPython 3.12.14, pytest 9.2.0 and Git 2.56.1. In a checkout of either
revision, copy both tests into the paths below and run from the repository root.
The temporary histories use actual Git commands and a synthetic registration.
Hashes of temporary commits and runtime vary. The original challenge needs
the archived #196 files, so run it separately there.

```sh
export PYTHONPATH=. OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
python -m pytest -q -p no:cacheprovider --tb=short \
  experiments/sandbox_foundation/tests/test_vii_empirical_history.py \
  experiments/sandbox_foundation/tests/test_vii_reference_report.py
# Original #196 probe
python -m pytest -q --tb=short docs/research/vitriol/hostile-integrity/challenge.py
```

A pre-fix failure here means an inconsistent receipt was accepted. A green
rerun would only cover these particular mutations. Eligibility, source-family
independence, uncertainty adequacy, arithmetic replay of the physical model,
and the real installed reference execution all require their own evidence.

## Corrections

The full path history includes edits, type changes, deletions and
additions across parents. Each publication must match the settled
bytes. In a second challenge a local Git replacement ref hid the edited
result even with the longer walk. See [red output](guard-replace-red.json)
and [retest](guard-literal.txt). Git reads now ignore replacement objects.
The fixture is a private temporary repository. No shared refs are edited.
This still requires a trusted complete checkout and an independently
reviewed evidence source.

Frozen tiers must agree with the registry and receipt. A JSON fraction
which cannot survive the reader's shortest decimal representation is
refused at ingress. This prevents underflow and decimal aliases. It
does not assert exact real arithmetic for other binary64 calculations.
[Initial tests](guard-3.txt) predate the local-replacement repair.

The live lane validates pinned file membership, versions, paths, hashes,
unique keys, success flags and manifest scope against the local repository.
It never opens files named by an imported report. The check detects
internal contradictions. Authentication still depends on trusted workflow
execution and the provenance of the artifact and checkout.

To check both repairs on either branch, run from the repository root

```bash
python -m pytest -q experiments/sandbox_foundation/tests/test_{xxv_science_status,xxv_live_report,vii_literal_history,vii_empirical_history,vii_reference_report}.py
```

The new 23 controls raise the sandbox floor by 23. These consistency
tests do not execute a live reference, so the designated floor is unchanged.
The original archived XML used by challenge.py belongs to #196.

## Independent arithmetic check of the archived S6B factorial

Run `python docs/research/vitriol/hostile-integrity/arithmetic.py` at #196
and compare stdout with `arithmetic.json`. The script reads the pinned S6B
cell decimals exactly as rational numbers. Each dimension maps each adjacent
absent/present pair to their sum and present-minus-absent difference. By
distributivity, each differenced dimension contributes its signed contrast
and each summed dimension marginalizes that factor. After three passes the
first coefficient is the grand sum and each other coefficient is a contrast.
Divide by eight for the mean or four for an effect, per §6.

Across 17 fields, all 255 stored scalar summaries agreed within the audit's
absolute 1e-12 threshold. The largest discrepancy was 2.68272e-15 in the
dilute BC pH contrast. All 98 pH classifications agreed. An in-memory
1e-7 change to a single O2 cell exceeded the threshold. This retrospective
summary check addresses the arithmetic of the archived bytes only. It
provides no independent measurement or solver accuracy bound.
