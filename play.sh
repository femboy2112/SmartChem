#!/usr/bin/env bash
# Launch the source-only lab from a trusted checkout on Linux.
set -euo pipefail
cd -- "$(dirname -- "$0")"

export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
unset PYTHONHOME PYTHONPATH
env_dir=.smartchem-play/.venv
python="$env_dir/bin/python"
if [[ ! -f "$env_dir/installed" ]]; then
    if ! command -v python3.12 >/dev/null; then
        echo "Install Python 3.12 with venv support, then run bash play.sh again." >&2
        exit 1
    fi
    echo "First start. Setting up SmartChem in $env_dir. This may need a download."
    python3.12 -m venv "$env_dir"
    "$python" -m pip install --disable-pip-version-check -e .
    "$python" -m pip check
    touch "$env_dir/installed"
fi
echo "Leave this terminal open. Press Ctrl+C here to stop SmartChem."
exec "$python" -m experiments.vitriol serve
