set -euo pipefail
base="$1";shift
cd "$base/source"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PATH="$base/env/bin:$PATH"
for app in "$@";do
   echo "$(date -u) $app"
   if [ "$app" = 'e2e' ]; then
      python -m experiments.vitriol.e2e --out "$base/browser" > "$base/browser.json" 2> "$base/browser.txt"
      python -c "from pathlib import Path; p=Path('$base'); assert (p/'browser/davies.json').read_bytes()+bytes([10])==(p/'exchange.json').read_bytes()"
   else
      python -m experiments.vitriol."$app" --screenshots "$base/$app" > "$base/$app.log" 2>&1
      tail -1 "$base/$app.log"
   fi
done
