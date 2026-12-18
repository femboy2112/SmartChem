# Reference reproduction for issue #166

The science workflow checks the **complete historical output** for each of three PHREEQC experiments. It also checks the source notes that explain which assumptions they share. A successful replay establishes reproducibility for the tested environment. All three runs use the same solver family. These checks establish no independent empirical validation.

## Observed failure and repair

On release commit `14dfec86a3f03237e134d2152019f32fb39e3f79`, all three [clean reruns](previous-clean.txt) matched the stored bytes. In a separate full-history clone of that commit, I made three changes at once under `experiments/sandbox_foundation/benchmarks/`.

| File | Mutation |
| --- | --- |
| `carbonate_na_pair_s6/result_s6b_factorial.json` | Removed the file. |
| `carbonate_na_pair_s6/S6B_FACTORIAL_VERDICT.md` | Replaced the note with `Mutant with source family note removed.` and a final LF. |
| `pitzer_anomaly_xxiv/result_pitzer_anomaly_xxiv.json` | Set `database_sha256` to 64 zeros and `cells.P0_pinned.pH_phreeqc` to `0.0`. Serialized with sorted keys, indent 1 and final LF. |

All 79 designated cases still passed, with four warnings and no skips ([log](previous-mutant.txt), [JUnit](previous-mutant.xml)). The [pin reports](previous-mutant-hashes.json) matched before and after the run. Tests consumed part of each result and the factorial byte comparison could be skipped by deleting the file.

- `ee57841dd6d5462dd4bd8c168f301afa20770ffa` fixed the new acceptance conditions before adding pins. [Eight missing pins failed](red.txt). The ninth case checked the existing XXIV note.
- `bfb58dccea3b57a4e64a9467ca737e24c33c7fe4` added the eight [historical hashes](../../../../experiments/sandbox_foundation/science/expected_hashes.json) and unconditional in-memory serialization checks in the three designated solver tests. Running `science.verify_hashes --root PATH_TO_MUTANT --vendored-only` against the same damaged clone [rejected all three changes](after-mutant.txt) with exit 1. No historical file or workflow changed.

## What is checked

| Experiment | Required result | Source-family scope |
| --- | --- | --- |
| XXI §6 | `result_s6_na_pair_ablation.json` | The preregistration and `S6_NA_PAIR_ABLATION_NOTES.md` §5 document the shared minteq.v4 activity model, K1/K2 lineage and molal basis. The SmartChem grid column is loaded from earlier results. |
| XXII §6 | `result_s6b_factorial.json` | The factorial preregistration and `S6B_FACTORIAL_VERDICT.md` §6A record the common NIST46 log K lineage. The second live evaluation must still reproduce the first. |
| XXIV III-B | `result_pitzer_anomaly_xxiv.json` | The XXIII `CONVENTION_BRIDGE_VERDICT.md` identifies the original comparison. [XXIV III-B](../../OPERATION_XXIV_SOURCE_GROUNDING.md) separates the reproduced perturbations from the inferred Harned fitting history. Its section bytes are checked separately because the source note lies outside the benchmark copy. |

The three designated tests use each original serializer, including ordering, numeric types and final newline. Reproduction requires byte equality in the declared Linux x86-64 CPython 3.12 environment with hash-locked phreeqpython 1.6.2. This is a drift detector. A change of platform, libraries or rounding can require investigation. It gives no physical error bound. The scientific tolerances in the original discriminators remain in force.

A pinned historical note is evidence of what was recorded. For example, XXIV III-B quotes `U_R = 0.0029`, while the stored Pitzer cells report `0.003015`. The P1 residual exceeds both values. This check preserves both source records and leaves interpretation of their uncertainty conventions open.

## Local receipts

On the [recorded environment](runtime.json), the designated suite had **88 passes, zero skips and four SciPy overflow warnings** in the existing open-calcite kinetic-scale control ([log](science.txt), [JUnit](science.xml), [manifest verdict](junit.json)). All 25 [before](hashes-before.json) and [after](hashes-after.json) hashes agreed. The science helper suite had [34 passes](status.xml). The [four hostile controls](challenge.xml) rejected a boolean in a numeric field, the same wrong label in both factorial runs, one ULP of Pitzer drift, every missing result, and a missing or altered source section. Each required benchmark pin also had missing-file and one-byte controls in the designated suite.

The new floors use the 79 and 1,562 passes on [hosted baseline run 50100633905](https://github.com/femboy2112/SmartChem/actions/runs/50100633905) plus nine new cases. The complete sandbox [collected 1,571 locally](collection.txt). Full execution and the exact-head hosted verdict are separate checks.

From the repository root with the science workflow dependencies installed and full history available, run

```bash
set -eu
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
out=$(mktemp -d)
s=experiments/sandbox_foundation/science
mod=experiments.sandbox_foundation.science
tests=$(python -c "import json; print(' '.join(json.load(open('$s/manifest.json'))['tests']))")
python -m "$mod.verify_hashes" --report "$out/before.json"
python -m pytest -p no:cacheprovider -q -rs --junit-xml "$out/science.xml" $tests
python -m "$mod.check_junit" "$out/science.xml" --manifest "$s/manifest.json"
python -m "$mod.verify_hashes" --report "$out/after.json"
cmp "$out/before.json" "$out/after.json"
python -m pytest -p no:cacheprovider -q -rs experiments/sandbox_foundation/tests/test_xxv_science_status.py
python -m pytest -p no:cacheprovider -q -rs docs/research/vitriol/integrity/challenge.py
```
