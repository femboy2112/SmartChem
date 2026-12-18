set -euo pipefail
base=/workspace/vii/fresh-1f195f4
mkdir "$base"
git rev-parse HEAD |tee "$base/commit.txt"
git archive -o "$base/source.zip" HEAD
unzip -q "$base/source.zip" -d "$base/source"
cd "$base/source"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
/workspace/venv/bin/python -m venv "$base/env"
export PATH="$base/env/bin:$PATH"
python -m pip install -e . > "$base/install.txt"
python -m pip check |tee -a "$base/install.txt"
python -m pip freeze |tee -a "$base/install.txt"
python -m experiments.vitriol demo 1 > "$base/input.json"
python -m experiments.vitriol run "$base/input.json" > "$base/exchange.json"
pin=$(python -c "import json; print(json.load(open('$base/exchange.json'))['verification']['record_sha256'])")
echo "$pin"
python -m experiments.vitriol replay "$base/exchange.json" --pin "$pin" > "$base/replay.json"
cmp "$base/replay.json" "$base/exchange.json"
sha256sum "$base/exchange.json"
python -m pip install playwright > "$base/pw.txt"
python -m pip check
python -m pip freeze > "$base/freeze.txt"
bash docs/research/vitriol/series/reproduce.sh > "$base/roundtrip.txt" 2>&1
tail -4 "$base/roundtrip.txt"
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
