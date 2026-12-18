set -euo pipefail
export PATH=/workspace/venv/bin:$PATH OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 RECEIPTS=/workspace/vii/guard-frames
mkdir "$RECEIPTS"
for t in mainline basis green vii/confirmed; do
   cd /workspace/$t
   git rev-parse HEAD
   python - < /workspace/vii/kernel_probe.py
done
