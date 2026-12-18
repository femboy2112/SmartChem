set -euo pipefail
base=/workspace/vii/fresh-db64c03
export PATH="$base/env/bin:$PATH"
cd "$base/source"
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
series() { python -m experiments.vitriol.ensemble "$@"; }
pin() { python -c 'import json, sys; print(json.load(sys.stdin)["pin"])' < "$1"; }
python -m experiments.vitriol demo 3 > calcite.json
python -m experiments.vitriol demo 1 | series compose - calcite.json > plan.json
series anchor plan.json > initial.json
series start - trials --pin "$(pin initial.json)" --limit 1 < plan.json > first.json
series resume plan.json trials --pin "$(pin first.json)" --limit 1 > final.json
series verify plan.json trials --pin "$(pin final.json)" > checked.json
cmp final.json checked.json
