# Production regression evidence

These are separate runs. Counts overlap. A passing research solver or package
trial cannot substitute for the production jobs. The [workflow auditor](../README.md)
checks hosted execution separately. Links below use the local runner output.
The JSON manifests preserve every batch XML hash, counts and individual
skips with reasons. Absolute paths identify the temporary worktrees.

| Revision | Environment | Observations |
|---|---|---|
| [b4209dd](base.json) initial main | [3.12 without extras](base-versions.txt) | [8,219 passed and 87 skipped](base.txt) across 41 batches. [Baseline benchmark](base-bench.txt). |
| [b15fc1c](oracle.json) early V0 | [3.12 without extras](oracle-versions.txt) | [8,270 passed and 87 skipped](oracle.txt) across 41 batches. Identical skip names and reasons. [Benchmark](oracle-bench.txt). This head predates the coordination fix. |
| [f0ee716](rdkit.json) aligned V0 | 3.12 with RDKit 2026.09.3 | [171 passes, zero skips](rdkit.txt) rerunning the [18 files](rdkit-files.txt) with RDKit skips in the baseline. |
| [PR test merge](v0-merge-tree.txt) of f0ee716 | [PySCF job](https://github.com/femboy2112/SmartChem/actions/runs/50052106158/job/154300893926) | [8,325 passes, 51 skips](pyscf-154300893926.txt). The workflow imports PySCF and executes an actual calculation and the small benchmark. |

The 87 baseline skips consist of 35 RDKit, 37 PySCF or basis-dependent
cases including one collection skip, 14 gated slow calculations and one
scratch-only payload case. No slow test switch was passed. The real
backend benchmark declined three of eleven cases and the heuristic
declined five. No overall accuracy tier follows. The two lines of the
[merge tree file](v0-merge-tree.txt) contain the checkout commit, tree
and parents for the PR merge followed by the PR head. Both trees are
`7360842b3e2a71699d88bf2c02c4cf8c1f73cf94`.

### Reproduction

From a clean checkout at the listed full SHA, install the corresponding
development dependencies and run the following. Use a new output directory
for each run. The script collects counts from JUnit XML.

```bash
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
PY="$(command -v python)" LOGDIR="$(mktemp -d)" scripts/run_suite.sh
python -m smartchem.bench --split test --quiet
```

For the RDKit check install the depiction extra. Set EVIDENCE to the
absolute directory containing this file and run the following from f0ee716.

```bash
PY="$(command -v python)" LOGDIR="$(mktemp -d)" scripts/run_suite.sh $(cat "$EVIDENCE/rdkit-files.txt")
```

### PySCF and the extra skip

The [full optional run](coord.txt) on the code and tests at e53a3e4 gave
8,326 passes, 50 skips, zero failures and zero errors. [Environment](qc-versions.txt)
and [batch manifest](coord.json). Only the two charter documents differ
from f0ee716. The 50 skips cover 35 RDKit, 14 slow and one scratch payload
case. The [small quantum benchmark](qc-bench.txt) ran with the same
coverage exclusions as the PR.

```bash
python -m pip install -e '.[dev,qc]'
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
PY="$(command -v python)" LOGDIR="$(mktemp -d)" scripts/run_suite.sh
python -m smartchem.bench --split test --quiet --oracle heuristic --oracle ccsdt-tz
```

Batch 19 was the only count difference between hosted and local PySCF runs.
On f0ee716 the [same ten files](batch19-files.txt) reproduced the local
count with [Graphviz available](batch19-full.txt), then the hosted count with
[a restricted PATH](batch19-path.txt). The latter skipped the optional
`tests/test_graph_projection.py:357` case. This explains how the observed
difference can arise. The hosted green job provides aggregate counts,
without a per-case XML artifact to prove which individual case skipped.
Set EVIDENCE as above. The second command assumes an isolated virtual
environment with no Graphviz executable in its bin directory.

```bash
PY="$(command -v python)"
"$PY" -m pytest -p no:cacheprovider -q -rs $(cat "$EVIDENCE/batch19-files.txt")
PATH="$(dirname "$PY")" "$PY" -m pytest -p no:cacheprovider -q -rs $(cat "$EVIDENCE/batch19-files.txt")
```
