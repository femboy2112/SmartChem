set -euo pipefail
base=/workspace/vii/fresh-c08cc11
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
python -m docs.research.vitriol.playground.examples.check > "$base/examples.txt" 2>"$base/examples-http.log"
tail -3 "$base/examples.txt"
python -m experiments.vitriol world-example acetate > "$base/world.json"
python -m experiments.vitriol world-run "$base/world.json" > "$base/worldrec.json"
python -m experiments.vitriol world-open "$base/worldrec.json" > "$base/aqueous.json"
python -m experiments.vitriol field-acidity "$base/aqueous.json" > "$base/acidity.json"
python -m experiments.vitriol thermal-example | python -m experiments.vitriol thermal-run - > "$base/thermal.json"
python -m experiments.vitriol thermal-replay "$base/thermal.json" | cmp - "$base/thermal.json"
python -m experiments.vitriol field-example | python -m experiments.vitriol field-run - > "$base/tracer.json"
python -m experiments.vitriol field-bound "$base/tracer.json" > "$base/bound.json"
python -m experiments.vitriol field-transfers "$base/tracer.json" > "$base/transfers.json"
echo "CLI complete"
PYTHONPATH=. python docs/research/vitriol/lab/check_liquids.py > "$base/liquid-checks.json"
bash docs/research/vitriol/series/reproduce.sh > "$base/roundtrip.txt" 2>&1
tail -4 "$base/roundtrip.txt"
python -m experiments.vitriol.integrals "$base/tracer.json" > "$base/channel-integrals.json"
python - <<'PY'
import json,os
from pathlib import Path
from experiments.vitriol import core, field, integrals
base=Path(os.environ['VIRTUAL_SOURCE_TARGET'])
s=field.example()
s['scheme']='monolithic'
r=field.run(s)
out=integrals.certificate(s,r)
assert out['status']=='ENCLOSED' and len(out['steps'])==12
assert integrals.verify(s,r,out,expected_sha256=r['verification']['record_sha256'])
assert core.encode(out['steps'])==core.encode(json.loads((base/'channel-integrals.json').read_bytes())['steps'])
print('Monolithic and Strang reference channel intervals match across all 12 steps')
PY
python -m experiments.vitriol field-integrals "$base/tracer.json" | cmp - "$base/channel-integrals.json"
