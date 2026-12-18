#!/usr/bin/env bash
# Offline runtime for a trusted SmartChem source checkout. Never unpack an
# experiment, invoke an imported program, or download an unpinned build here.
set -euo pipefail
unset PYTHONHOME PYTHONPATH
export PIP_CONFIG_FILE=/dev/null
here=$(cd -- "$(dirname -- "$0")" && pwd -P)
python=${VITRIOL_PYTHON:-python3.12}
"$python" -I -c '
import platform, sys
if (sys.platform, sys.implementation.name, sys.version_info[:2], platform.machine()) != ("linux", "cpython", (3,12), "x86_64"):
    sys.exit("This wheel cache requires CPython 3.12 on Linux x86_64.")
'
flags=(--no-deps --only-binary=:all: --require-hashes -r "$here/runtime.txt")
pip=( -I -m pip --isolated --disable-pip-version-check --no-cache-dir )
if [[ $# == 2 && $1 == cache ]]; then
    mkdir -- "$2"
    "$python" "${pip[@]}" download --dest "$2" "${flags[@]}"
elif [[ $# == 3 && $1 == install ]]; then
    # Resolve the cache to a local directory before passing it to pip.
    wheels=$(cd -- "$2" && pwd -P)
    "$python" -I - "$wheels" <<'PYCODE'
import sys
from pathlib import Path

files = list(Path(sys.argv[1]).iterdir())
expected = {
    "numpy-2.5.5-cp312-cp312-manylinux_2_27_x86_64.manylinux_2_28_x86_64.whl",
    "scipy-1.18.1-cp312-cp312-manylinux_2_27_x86_64.manylinux_2_28_x86_64.whl",
}
if {f.name for f in files} != expected or any(f.is_symlink() or not f.is_file() for f in files):
    sys.exit("Expected only the two pinned regular wheel files.")
PYCODE
    mkdir -m 700 -- "$3"
    envdir=$(cd -- "$3" && pwd -P)
    "$python" -I -m venv "$envdir"
    "$envdir/bin/python" "${pip[@]}" install --no-index --find-links "$wheels" "${flags[@]}"
    "$envdir/bin/python" "${pip[@]}" check
else
    printf 'usage: bash setup.sh cache NEW_WHEEL_DIRECTORY\n       bash setup.sh install WHEEL_DIRECTORY NEW_ENV_DIRECTORY\n' >&2
    exit 2
fi
