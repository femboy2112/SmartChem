# Check inventory addressing, arithmetic and authority before trusting a result

The [probe](probe.py) on #188 at
7b99b0b057b817a66d6346e67206aac09f8ba783 [reproduces](before.json)
three failures with unchanged declaration hashes. One stale lookup hid
100 mol of undeclared stock from endpoint verification. An empty cache
promoted an unregistered kinetic law to audited. A coupled model with
2⁵³ + 1 atoms in a formula projected 2⁵³ and reported a passing endpoint.

[The repaired run](after.json) rejects all three. On the valid
three-slot exchange, the world certificate, endpoint source digest,
binary endpoint values and ledger representation digest agreed exactly
between that baseline and 5895f865f1709056fd3ff5e42d808a86eedd8448.
This checks one case. A workbench pin over source files changes when
those files change.

## Discriminators and fixes

* [19 failures, 3 controls](index-red.txt) at bd9345b. The
  [inventory probes](../../../../experiments/sandbox_foundation/tests/test_vii_inventory_index.py)
  cover stock, feed, global components, endpoint and ledger replay.
  5b0f6c1 requires every index to be a plain dictionary containing
  exactly one native integer position for each declared column.
  [Initial focused regression](index-green.txt).
* [9 failures, 2 controls](admission-red.txt) at 281283b.
  4f7e2a6 derives all four operator and rate restrictions from the
  descriptors used for the world digest. The same integer range gate
  covers standalone and coupled execution. Symbolic conservation still
  uses Python integers. The existing float policy conservatively caps
  absolute coefficients at 2⁵³, including cases where a particular
  larger integer happens to be representable.
  [33 initial controls](admission-green.txt).
* [4 more failures](numpy-red.txt) at f9bc4df. On NumPy 2.5.5,
  a float64 value of 2⁵³ compares equal to the Python integer 2⁵³ + 1.
  An ndarray subclass also changed matrix operations under identical
  bytes. b44c3e2 checks the types of both proof rows and float matrices
  before relying on their values.
* [One callback failure](receipt-red.txt) at 19cb35c. A law cleared its
  restriction during evaluation. 5895f86 verifies the coupled certificate
  again before constructing a receipt. See the
  [arithmetic and authority tests](../../../../experiments/sandbox_foundation/tests/test_vii_derived_admission.py).
  This is a check on persistent state at the two boundaries. Python
  callbacks remain trusted code. It cannot detect every transient change,
  establish model validity or secure arbitrary Python execution.

## Reproduce

Use the checkout root on the repaired branch, with the scientific
dependencies recorded in the [focused run](receipt-312.txt).

```bash
set -euo pipefail
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
d=docs/research/vitriol/index-guard
sha256sum -c "$d/source.sha256"
python - < "$d/probe.py" | diff - "$d/after.json"
bash "$d/check.sh"
```

To reproduce the original [counterexamples](before.json), use the
same script on a clean archive of the baseline.

```bash
base=$(mktemp -d)
git archive 7b99b0b smartchem experiments | tar -x -C "$base"
(cd "$base" && python -) < "$d/probe.py" | diff - "$d/before.json"
```

## Local evidence

The earlier workspace session ended during review. Both initial
4f7e2a6 logs contained complete 290-test summaries on
[3.10](check-310.txt) and [3.12](check-312.txt). An independent
[3.12 repeat](check-312-repeat.txt) also passed 290. The overlapping
b44c3e2 checks on [3.10](final-310.txt) and [3.12](final-312.txt)
each collected 294 cases. The callback regression was added while
those jobs were in flight. Treat both as intermediate observations
only. The end-of-solve check requires a fresh run.

On 5895f86 the [3.10 run](receipt-310.txt) covers just the 38 new tests.
The [3.12 run](receipt-312.txt) passed all 295 cases from the full
focused [file list](check.sh). Neither run skipped a test.
These checks overlap. Hosted science, production and integrated-tree
verification are separate.
