set -euo pipefail
v=qc
name=final-$v
base=/workspace/vii
cd "$base/$name"
git rev-parse HEAD
git diff --exit-code
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
export PATH="$base/$name-env/bin:$PATH"
export PY="$base/$name-env/bin/python" LOGDIR="$base/$name-resumed"
python -VV
python -m pip check
python -m pip freeze
n=$(find "$base/$name-results" -name 'batch_*.xml'|wc -l)
mapfile -t files < <(ls tests/test_*.py |LC_ALL=C sort |grep -Ev 'tests/test_(structure_descent|synthesize_provider|routes|resonance_identity|resonance_actual_work|resonance_cost)\.py$'| tail -n +$((1+(n-6)*10)))
echo "After $n completed batch files, resuming from ${files[0]} through ${files[-1]} with ${#files[@]} files"
grep -F "${files[0]##*/}" "$base/$name.log"
bash scripts/run_suite.sh "${files[@]}"
python -m smartchem.bench --split test --quiet --oracle heuristic --oracle ccsdt-tz
