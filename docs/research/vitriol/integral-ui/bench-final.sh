set -euo pipefail
export PATH=/workspace/venv/bin:$PATH OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
git rev-parse HEAD
python -m pytest -p no:cacheprovider -q -rs --tb=short experiments/sandbox_foundation/tests/test_vii_{catalog,progress,instrument,child_bindings,integral_ui,integrals}.py
python -m experiments.vitriol.integrals_e2e --screenshots ../final-integration
python -m experiments.vitriol.field_e2e --screenshots ../final-integration-field
