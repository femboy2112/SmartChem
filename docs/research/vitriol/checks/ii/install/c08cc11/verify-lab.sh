set -euo pipefail
export VIRTUAL_SOURCE_TARGET=/workspace/vii/fresh-c08cc11
p=/workspace/vii
bash "$p/fresh10.sh" > "$p/fresh10.log" 2>&1
tail -6 "$p/fresh10.log"
bash "$p/browser-check.sh" "$VIRTUAL_SOURCE_TARGET" play_e2e bridge_e2e world_e2e e2e field_e2e transfers_e2e integrals_e2e restart_e2e thermal_e2e provider_e2e > "$p/browser-c08cc11.log" 2>&1
tail -6 "$p/browser-c08cc11.log"
