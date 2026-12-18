set -euo pipefail
m=experiments/sandbox_foundation/science/manifest.json
j=experiments/sandbox_foundation/science/MANIFEST_CHANGE_JUSTIFICATION.md
temp=$(mktemp -d)
trap 'rm -rf "$temp"' EXIT
git show "1f195f4:$m" > "$temp/base"
for head in 0a78ccb 96143d5; do
    git show -s --format='%H %T' "$head"
    git show "$head:$m" > "$temp/head"
    args=(--base "$temp/base" --head "$temp/head" --justification "$temp/absent")
    if git cat-file -e "$head:$j" 2>/dev/null; then
        git show "$head:$j" > "$temp/absent"
    fi
    if git cat-file -e "1f195f4:$j" 2>/dev/null; then
        git show "1f195f4:$j" > "$temp/base-note"
        args+=(--base-justification "$temp/base-note")
    fi
    if python -m experiments.sandbox_foundation.science.manifest_guard "${args[@]}"; then
        test "$head" = 96143d5
        cmp "$temp/base" "$temp/head"
    else
        test "$head" = 0a78ccb
    fi
done
