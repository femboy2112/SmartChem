set -euo pipefail
d=/workspace/vii/build-$1
test "$(git rev-parse --short HEAD)" = "$1"
export PATH=/workspace/venv/bin:$PATH OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
mkdir -p "$d";git rev-parse HEAD >"$d/head"
python scripts/build_release.py --out "$d/one" > "$d/one.log"
python scripts/build_release.py --out "$d/two" > "$d/two.log"
diff -qr "$d/one" "$d/two"
(cd "$d/one" && sha256sum * > ../sha256)
python experiments/v0_9_5_install_matrix.py --wheel "$d"/one/*.whl --sdist "$d"/one/*.tar.gz --source-tree "$PWD" --source-python "$(command -v python)" --out "$d/matrix" --work "$d/matrix-venvs"
