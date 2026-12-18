set -euo pipefail
export PATH=/workspace/venv/bin:$PATH OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
v=experiments/sandbox_foundation
s=$v/science
t=$v/tests
git show -s --format='%H %T %P'
python -VV
python -m pip check
python -m experiments.sandbox_foundation.science.verify_hashes
tests=$(python -c "import json;print(' '.join(json.load(open('$s/manifest.json'))['tests']))")
python -m pytest -q -p no:cacheprovider -rs --junit-xml "$1-designated.xml" $tests
python -m experiments.sandbox_foundation.science.check_junit "$1-designated.xml" --manifest "$s/manifest.json"
extra=("$t"/test_{vii_inventory_index,vii_derived_admission,green_endpoint,principia_green,xxiii_s4_solid_equilibrium}.py)
if [[ -e "$t/test_vii_affine_trajectory.py" ]];then extra+=("$t/test_vii_affine_trajectory.py");fi
printf '%s\n' "${extra[@]}"
python -m pytest -q -p no:cacheprovider -rs --tb=short "${extra[@]}"
python -m experiments.sandbox_foundation.science.verify_hashes
