set -euo pipefail
root=$PWD
D=/workspace/vii/offline/check
P=$root/docs/research/vitriol/offline
export VITRIOL_PYTHON=/workspace/venv/bin/python OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
fresh=/workspace/vii/fresh-870a44f
git rev-parse HEAD
mkdir "$D"
cd "$D"
cp -r ../locked .
sha256sum locked/*
mkdir bad
cp locked/numpy* bad/
if bash "$P/setup.sh" install bad missing; then exit 1; fi
cp locked/scipy* bad/
printf x >>bad/scipy*.whl
if bash "$P/setup.sh" install bad changed; then exit 1; fi
bash "$P/setup.sh" install locked fresh
if bash "$P/setup.sh" install locked fresh; then exit 1; fi
export PATH="$D/fresh/bin:$PATH"
python -V
python -m pip freeze
mkdir code
unzip -q "$fresh/source.zip" -d code
cd code
python -m experiments.vitriol replay "$fresh/exchange.json" --pin 0ade356150e4c8f92a4aef22d941cc4a69a9f1fde945008f2ae7a80ab4d379cc > "$D/second.json"
cmp "$D/second.json" "$fresh/exchange.json"
python -m experiments.vitriol.integrals "$fresh/tracer.json" > "$D/second-channel.json"
cmp "$D/second-channel.json" "$fresh/channel-integrals.json"
sha256sum "$D"/second*.json "$fresh/exchange.json" "$fresh/channel-integrals.json"
python - "$fresh" < "$P/check.py"
