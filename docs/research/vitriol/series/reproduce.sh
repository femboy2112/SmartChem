#!/usr/bin/env bash
# Use a fresh directory, on a filesystem with hard links and atomic renames.
set -euo pipefail
d=$(mktemp -d)
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
if [[ -e .git ]] && command -v git >/dev/null; then
    git rev-parse --verify HEAD
else
    echo "Source snapshot, Git revision unavailable"
fi
python -c 'from experiments.vitriol import core; print("Kernel SHA-256", core._source_pin())'
python -V
series() { python -m experiments.vitriol.ensemble "$@"; }
pin() { python -c 'import json,sys; print(json.load(sys.stdin)["pin"])' < "$1"; }
series example > "$d/plan.json"
series start "$d/plan.json" "$d/stopped" --limit 1 > "$d/first.json"
cp -R "$d/stopped" "$d/copy"
series resume "$d/plan.json" "$d/copy" --pin "$(pin "$d/first.json")" > "$d/restored.json"
series verify "$d/plan.json" "$d/copy" --pin "$(pin "$d/restored.json")" > "$d/replayed.json"
series start "$d/plan.json" "$d/continuous" > "$d/direct.json"
cmp "$d/direct.json" "$d/replayed.json"
cmp "$d/direct.json" "$d/restored.json"
diff -rq "$d/copy" "$d/continuous"
python -m experiments.vitriol demo 1 > "$d/single.json"
python -m experiments.vitriol run "$d/single.json" > "$d/record.json"
python - "$d" <<'PY'
from pathlib import Path
import json
import sys
d = Path(sys.argv[1])
assert (d/'record.json').read_bytes() == (d/'copy/0001.json').read_bytes() + b'\n'
state = json.loads((d/'replayed.json').read_text())
assert state["complete"] is True and state["completed"] == 3
print(json.dumps(state, sort_keys=True, indent=2))
PY
(cd "$d"; sha256sum plan.json copy/*.json)
echo "Resumed, replayed and uninterrupted outputs match. Standalone exchange matches."
