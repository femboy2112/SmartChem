set -euo pipefail
export PATH=/workspace/venv/bin:$PATH OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
export UV_PYTHON_INSTALL_DIR=/workspace/scratch/green/pythons
tag=$(git rev-parse --short HEAD)
d=/workspace/vii/build-$tag
test "$(cat "$d/head")" = "$(git rev-parse HEAD)"
python experiments/v0_9_5_install_matrix.py --wheel "$d"/one/*.whl --sdist "$d"/one/*.tar.gz --source-tree "$PWD" --source-python "$(command -v python)" --out "$d/matrix-all" --work "$d/full-venvs" >"$d/install-all.log" 2>&1
python - "$d" <<'PY'
import json,sys
from pathlib import Path
d=Path(sys.argv[1])
data=json.loads((d/'matrix-all/install_matrix.json').read_bytes())
assert len(data["environments"])==8 and len(data["commands"])==13
assert not data["interpreters_unavailable"] and not data["failures"]
print(d, data["verdict"],data["interpreters_tested"],data['implementation_digest_source'])
PY
