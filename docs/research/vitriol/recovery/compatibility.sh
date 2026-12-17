#!/usr/bin/env bash
# Run at the checkout root. Supply a second Python with a distinct runtime.
set -euo pipefail
second=${1:?supply another Python interpreter}
legacy=8f4829744fd1d3546e5acf660743e48c37957d83
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
unset PYTHONPATH
scratch=$(mktemp -d)
trap 'rm -rf -- "$scratch"' EXIT
mkdir "$scratch/original"
git archive "$legacy" smartchem experiments | tar -x -C "$scratch/original"
printf 'Original %s\nCurrent  %s\n' "$legacy" "$(git rev-parse HEAD)"
for interpreter in python "$second"; do
    "$interpreter" -c 'import platform, numpy, scipy, smartchem; print(platform.python_version(), numpy.__version__, scipy.__version__, smartchem.__version__)'
done
series() { python -m experiments.vitriol.ensemble "$@"; }
retained_pin() { python -c 'import sys, json; print(json.load(sys.stdin)["pin"])' < "$1"; }
require_refusal() {
    local reason=$1
    shift
    local status=0
    "$@" > "$scratch/stdout" 2> "$scratch/stderr" || status=$?
    test "$status" = 2
    test ! -s "$scratch/stdout"
    grep -F "$reason" "$scratch/stderr"
}
plan="$scratch/plan.json"
python -m experiments.vitriol demo 1 | series compose - > "$plan"
(
    cd "$scratch/original"
    series start "$plan" "$scratch/old" > "$scratch/original.json"
    series verify "$plan" "$scratch/old" --pin "$(retained_pin "$scratch/original.json")" > "$scratch/replayed.json"
    cmp "$scratch/original.json" "$scratch/replayed.json"
)
cp -a "$scratch/old" "$scratch/saved"
require_refusal 'legacy checkpoint requires' series resume "$plan" "$scratch/old" --pin "$(retained_pin "$scratch/original.json")"
diff -rq "$scratch/old" "$scratch/saved"

series anchor - < "$plan" > "$scratch/anchor.json"
series start - "$scratch/new" --pin "$(retained_pin "$scratch/anchor.json")" < "$plan" > "$scratch/current.json"
cp -a "$scratch/new" "$scratch/copy"
require_refusal 'checkpoint does not match plan, runtime or source' "$second" -m experiments.vitriol.ensemble recover "$plan" "$scratch/copy" --pin "$(retained_pin "$scratch/current.json")"
diff -rq "$scratch/new" "$scratch/copy"
series recover - "$scratch/copy" --pin "$(retained_pin "$scratch/anchor.json")" < "$plan" > "$scratch/recovered.json"
cmp "$scratch/current.json" "$scratch/recovered.json"
diff -rq "$scratch/new" "$scratch/copy"
python - "$scratch" <<'PY'
import json
import sys
from pathlib import Path

scratch = Path(sys.argv[1])
states = [json.loads((scratch / name).read_bytes()) for name in ("original.json", "current.json")]
for state in states:
    print(state["schema"], "source", state["source_sha256"], "members", state["members"])
assert [s["schema"] for s in states] == ["vitriol-checkpoint/1", "vitriol-checkpoint/2"]
if states[0]["source_sha256"] == states[1]["source_sha256"]:
    assert (scratch/"old"/"0001.json").read_bytes() == (scratch/"new"/"0001.json").read_bytes()
    print("Same scientific source. Standalone member bytes preserved across journal change.")
else:
    print("Scientific source changed. Member parity across revisions unevaluated.")
PY
