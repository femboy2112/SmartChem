#!/usr/bin/env bash
set -euo pipefail
version=$1
name=prod8-${version}
base=/workspace/vii
git worktree add --detach "$base/$name" 8a78a6f
cd "$base/$name"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
if [ "$version" = 310 ]; then
  py=/workspace/scratch/green/pythons/cpython-3.10.22-linux-x86_64-gnu/bin/python3.10
else
  py=/workspace/venv/bin/python
fi
"$py" -m venv "$base/$name-env"
export PATH="$base/$name-env/bin:$PATH"
export PY="$base/$name-env/bin/python" LOGDIR="$base/$name-results"
git rev-parse HEAD
python -VV
python -m pip install --disable-pip-version-check -q -e '.[dev]'
python -m pip check
python -m pip freeze
bash scripts/run_suite.sh
python -m smartchem.bench --split test --quiet
