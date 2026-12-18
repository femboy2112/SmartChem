# Did every collected test reach a production batch?

This extra cross-check measures case coverage. The production suite
remains `scripts/run_suite.sh` with its baseline benchmark. See
[criteria](CRITERIA.md) at d2f7bf27a0ed8f53013725a44f75f2b63496ce7a.
The inventory imports test modules but does not execute their tests.
It checks for uncommitted changes before collection. Use a clean worktree
for the exact revision and a separate log directory for each interpreter.

The first reader refused a row in batch 17 because its classname was
empty. Pytest emits a distinct skipped entry for a module skipped during
collection. Here it was `tests/test_eris_reuse.py`, whose optional PySCF
dependency was absent. The revised reader requires that row to have
a matching module, collection-skip marker and exact independently
reported reason. It counts the module separately from individual cases.
A missing or substituted module cannot pass that check.

Use Python 3.10–3.12 with the environment of the run. D is the absolute
path to this directory in the ledger checkout. Start at the root of the
source checkout. Choose a new LOGDIR for each run.

```bash
set -e
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
export LOGDIR="$PWD/../$(basename "$PWD")-results"
export PY="$(command -v python)"
python - < "$D/collect_cases.py" > ../collection.log
{
  git rev-parse HEAD
  python -VV
  python -m pip freeze
  bash scripts/run_suite.sh
  python -m smartchem.bench --split test --quiet
} > ../runner.log 2>&1
python "$D/pack_logs.py" ../evidence.zip ../runner.log "../$(basename "$PWD")-inventory.json" "$LOGDIR"
python "$D/recount.py" ../evidence.zip
```

For an independent comparison, give recount.py both ZIPs for the same
head. It checks each XML case by identity, uniqueness and outcome,
including between interpreters. Raw skip reasons can include system paths.
Only the pass or skip designation is compared across hosts. The controls
remove and duplicate batches, substitute identities, add a hidden failure,
inflate counters and break XML syntax. No record here can turn a skip
into an executed test. Do not include credentials in the command log.

## First completed sweep

At 53434bd7621509e067ddc3e48c53ba8881c7cdaa under Python 3.12.14,
the runner reported 8,460 passes and 52 skips. There were 8,511
distinct collected cases across 369 modules, plus one skipped module
at collection. Each appears in exactly one of 43 batches. That runner
had the live reference solver installed, so its skip profile differs
from a core-only environment. This is an earlier development tree.
The heuristic benchmark declined five of eleven and reports conditional
MAE only. It gives no accuracy tier.

[Raw archive](prod.zip) · [Membership, skip reasons and mutation outcomes](comparison.json)

The [first recount](initial.txt) rejected the extra XML child that
Hypothesis writes in four batches. The reader now recognizes one
leading statistics block with named leaf properties. A failure hidden
in that block is separately challenged. It still rejects all seven
mutations. The code change was limited to the independent reader. No
test, counter or XML file was edited.

## Two core-only installations

At 8a78a6f17ca88c3fc910fd90f050d5804c9c2424 the
[3.10.22 archive](prod8-310.zip) and [3.12.14 archive](prod8-312.zip)
each account for the same 8,511 collected cases and one additional
module-level skip for PySCF. Both report 8,425 passes and 87 skipped
entries. The [independent recount](comparison.json) required identical
per-case outcomes across interpreters and rejected all seven mutations
on each. The legacy heuristic declined five of eleven benchmark items.

An environment interruption ended the initial commands after 27 and
35 complete XML batches respectively. Preserve the incomplete log in
each archive. The [continuation command](resume-prod.sh) in the original
environment reran each interrupted batch from its beginning and ran the
remaining modules. [Packing](resume_pack.py) requires disjoint complete
batch sets, checks the inventory head and passes the assembled reports
to the independent reader. No partial batch contributes credit.

The installed package sources, core tests, project metadata, scripts
and workflows are unchanged through d2c1353. Recheck that statement
with the following command. Experimental code changed. Repeat the
entire suite on any versioned candidate before release.

```bash
git diff --exit-code 8a78a6f d2c1353 -- smartchem tests pyproject.toml scripts .github
```

## PySCF continuation

The [optional run](prod-final.sh) uses the qc argument at
28db337c6dc2339c7ad98e84df6d8919b156ac42, with a real one-atom
wavefunction smoke check. An interruption left 27 complete XML files
and a partial batch 28. [Resume](resume-qc.sh) reruns all 154 files
in the remaining 16 batches from the beginning of that batch. Never
use the incomplete log to assign an outcome. The extension to
resume_pack.py also reproduced both previous core-only ZIPs byte for
byte. No completed optional verdict is implied by the resumption.

### Completed optional rerun

The [optional archive](final-qc.zip) covers all 43 batches using
the complete prefix and the new suffix. The [recount](comparison.json)
covers 8,516 collected cases in 370 modules, 8,466 passes and 50
skips. No module-level collection skip occurred in this environment.
The basis lookup emitted a PySCF warning about basis-set-exchange.
A successful one-atom HF smoke check cannot establish energy accuracy.

On the eleven-item test split, CCSD(T)/cc-pVTZ answered eight cases
and declined three. Its conditional MAE was 0.3997 eV. The legacy
heuristic answered six and declined five, conditional MAE 3.4950 eV.
The subsets differ. Neither earns an accuracy tier. See runner.log
inside the ZIP for the captured output, warning and coverage.
This run is on 28db337 and is separate from the two core-only runs.
