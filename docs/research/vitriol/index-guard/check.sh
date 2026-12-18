#!/usr/bin/env bash
set -euo pipefail
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
t=experiments/sandbox_foundation/tests
suite=(
  "$t"/test_vii_{inventory_index,derived_admission}.py
  "$t"/test_{green_endpoint,principia_green,general_kernel_xiv,general_kernel_p0_xv,general_coupled_xv}.py
  "$t"/test_{xvi_projection_admission,xvii_immutability,xviii_flux_ledger,xviii_identity_immutability,xix_coupled_core}.py
  "$t"/test_{xx_certificate_binds_rate_laws,xxi_s2_execution_identity,xxi_s7_exact_structural_arithmetic}.py
  "$t"/test_{xxii_s2_rate_law_registry,xxiii_s2_registry_authority,xxiii_s2b_ledger_integrity,xxiv_p0_certification}.py
)
git rev-parse HEAD
python -VV
python -c 'import numpy, pytest, scipy; print(numpy.__version__, scipy.__version__, pytest.__version__)'
python -m pytest -p no:cacheprovider -q -rs --tb=short "${suite[@]}"
