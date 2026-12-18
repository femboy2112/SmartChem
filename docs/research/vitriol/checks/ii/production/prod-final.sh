set -euo pipefail
base=/workspace/vii
kind=$1
case $kind in
  qc) install='.[dev,qc]'; py=/workspace/venv/bin/python;;
  312) install='.[dev]'; py=/workspace/venv/bin/python;;
  310) install='.[dev]'; py=/workspace/scratch/green/pythons/cpython-3.10.22-linux-x86_64-gnu/bin/python3.10;;
  *) exit 2;;
esac
name=final-$kind
git -C "$base/lab-snapshot" worktree add -q --detach "$base/$name" 28db337c6dc2339c7ad98e84df6d8919b156ac42
cd "$base/$name"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
"$py" -m venv "$base/$name-env"
export PATH="$base/$name-env/bin:$PATH" PY="$base/$name-env/bin/python" LOGDIR="$base/$name-results"
git rev-parse HEAD
python -VV
python -m pip install --disable-pip-version-check -q -e "$install"
python -m pip check
python -m pip freeze
if [[ $kind == qc ]];then
   python - <<'PY'
from smartchem.oracle import available_oracles
from smartchem.category import Molecule
from smartchem.oracle.pyscf_oracle import PYSCF_AVAILABLE, PySCFOracle
assert PYSCF_AVAILABLE and "ccsdt-cbs" in available_oracles()
result = PySCFOracle("HF", "cc-pVDZ", max_atoms=1).energy(Molecule.atom("H"))
assert result is not None and result.method.startswith("HF/cc-pVDZ")
print(result)
PY
fi
python - < docs/research/vitriol/checks/ii/production/collect_cases.py >../$name-collection.log 2>&1
tail -2 ../$name-collection.log
bash scripts/run_suite.sh
if [[ $kind == qc ]]; then
    python -m smartchem.bench --split test --quiet --oracle heuristic --oracle ccsdt-tz
else
    python -m smartchem.bench --split test --quiet
fi
