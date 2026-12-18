set -euo pipefail
export PATH=/workspace/venv/bin:$PATH OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1 BLIS_NUM_THREADS=1 PYTHONPATH=.
v=experiments/sandbox_foundation
t=$v/tests
git show -s --format='%H %T %P'
python -VV
python -m pip check
python -m experiments.sandbox_foundation.science.verify_hashes
python docs/research/vitriol/metrology/scales/recheck.py
python docs/research/vitriol/metrology/mutations.py
tests=("$t"/{test_calcite_basis_receipts,test_xxv_calcite_live_phreeqc,test_xxiii_s4_solid_equilibrium,test_xxv_standard_state_verdict,test_xxiv_standard_state,test_xxiv_sim_api_general,test_xxiv_p0_certification,test_sim_api_v2alpha,test_xxv_open_calcite,test_xxv_science_status}.py "$t"/test_vitriol_{lab,server}.py "$t"/test_vii_restart_*.py)
if [[ -e "$t"/test_principia_green.py ]];then
    tests+=("$t"/test_{principia_green,green_endpoint}.py)
fi
if [[ -e "$t"/test_vii_inventory_index.py ]];then
    tests+=("$t"/test_vii_inventory_index.py)
fi
printf '%s\n' "${tests[@]}"
python -m pytest -q -p no:cacheprovider -rs --tb=short "${tests[@]}"
python -m experiments.sandbox_foundation.science.verify_hashes
