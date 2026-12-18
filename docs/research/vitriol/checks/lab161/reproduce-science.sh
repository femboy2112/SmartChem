#!/usr/bin/env bash
set -euo pipefail
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
SCI=experiments/sandbox_foundation/science
OUT=${1:?supply a fresh output directory outside this checkout}
mkdir "$OUT"
git rev-parse HEAD
python -m pip check
python -m pip freeze > "$OUT/pip-freeze.txt"
python -c "import importlib.metadata as m, phreeqpython; v=m.version('phreeqpython');print(v); assert v=='1.6.2'"
python -m experiments.sandbox_foundation.science.verify_hashes --report "$OUT/hashes-before.json"
TESTS=$(python -c "import json; print(' '.join(json.load(open('$SCI/manifest.json'))['tests']))")
python -m pytest -p no:cacheprovider -q -rs --junit-xml "$OUT/science-junit.xml" $TESTS
python -m experiments.sandbox_foundation.science.check_junit "$OUT/science-junit.xml" --manifest "$SCI/manifest.json"
python -m pytest experiments/sandbox_foundation/tests -p no:cacheprovider -q -rs --junit-xml "$OUT/sandbox-junit.xml"
N=$(python -c "import json, sys; print(json.load(open(sys.argv[1]))['sandbox_expected_executed'])" "$SCI/manifest.json")
python -m experiments.sandbox_foundation.science.check_junit "$OUT/sandbox-junit.xml" --expected-executed "$N"
python -m experiments.sandbox_foundation.science.verify_hashes --report "$OUT/hashes-after.json"
python -m experiments.sandbox_foundation.science.status_record --run-commit "$(git rev-parse HEAD)" --production-head-sha "$(git rev-parse HEAD)" --science-junit "$OUT/science-junit.xml" --sandbox-junit "$OUT/sandbox-junit.xml" --hashes-report "$OUT/hashes-after.json" --out "$OUT/science-receipt.json"
