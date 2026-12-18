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
