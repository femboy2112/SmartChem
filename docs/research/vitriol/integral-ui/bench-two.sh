set -euo pipefail
export PATH=/workspace/venv/bin:$PATH OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
X=experiments/sandbox_foundation/tests
git rev-parse HEAD
python -m pytest -q -p no:cacheprovider "$X"/test_vii_{catalog,progress,instrument,child_bindings}.py
for test in bridge_e2e world_e2e field_e2e transfers_e2e restart_e2e provider_e2e thermal_e2e e2e; do
  echo "$test"
  if [ "$test" = e2e ]; then
    python -m experiments.vitriol.e2e --out ../bench-screens-two
  else
    python -m "experiments.vitriol.$test"
  fi
done
