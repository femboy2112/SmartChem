# Replay the current lab preview

From the [integrated branch](https://github.com/femboy2112/SmartChem/tree/vitriol/research-preview)
use the [setup and controls](https://github.com/femboy2112/SmartChem/blob/c52091c1bf1a3f50e03f760b37aa73c10015f24a/experiments/vitriol/README.md).
The 1.x package excludes these modules. Physical accuracy remains unverified.

[Single record](exchange.json) · [Comparison import](comparison.json)
· [Workbench](workbench.png) · [Mobile comparison](comparison-mobile.png)
· [Formal graph](graph.png)

Save a JSON file locally and use **Import** in the workbench. The
comparison exercises both an activity-model change and a volume change.
To isolate a single effect, fork the original experiment, change just
one setting and run again. Import re-executes both records on the local
server before displaying them.

## Reproduction

The [archive source](https://github.com/femboy2112/SmartChem/tree/cbc995a3e120566e9a55b12b6c0416cd7931b204)
has the [same package, experiments and tests](integration.txt) as the
updated integrated branch. [Fresh Linux installation](install.txt)
used CPython 3.12.14, NumPy 2.5.5 and SciPy 1.18.1. To check the same
export from the same runtime, use the following in the preview checkout.

```bash
d=docs/research/vitriol/checks/combined161
t=$(mktemp -d)
python -m experiments.vitriol demo 1 > "$t/input.json"
python -m experiments.vitriol run "$t/input.json" > "$t/record.json"
python -m experiments.vitriol replay "$d/exchange.json" \
  --pin 36cad540765a0df9e0165313b81b2fc6491adf9b6a2c9c2149eb560c664242ed > "$t/checked.json"
cmp "$d/exchange.json" "$t/record.json"
cmp "$d/exchange.json" "$t/checked.json"
```

The record field identifies canonical content excluding its own hash.
The entire CLI file, including its final newline, has SHA-256
`d7779e9d1abbe27de68041d6aa04ac58229b524750fdaab41bf40b518bf2f8a7`.
Keep an independently trusted copy of each pin. For a different runtime or
kernel use the [migration guide](https://github.com/femboy2112/SmartChem/blob/c52091c1bf1a3f50e03f760b37aa73c10015f24a/docs/research/vitriol/simulation-compatibility.md).

## Scope of the checks

- [Browser](browser.json) and [HTTP log](browser.txt) cover real desktop
  and mobile Chromium, a fresh profile, tampering, custom stages, comparison
  and cancellation. [Three-member series](roundtrip.txt) matched continuous,
  resumed, verified and individual runs.
- [Liquid projection](liquid-checks.json) follows the frozen
  [four-case calculation](https://github.com/femboy2112/SmartChem/blob/c52091c1bf1a3f50e03f760b37aa73c10015f24a/docs/research/vitriol/lab/liquid-control.md). The checker
  conditions on the displayed amounts. It cannot certify the rates.
- [Science](science-receipt.json) with [full log](run.txt) passed 88
  designated and 1,769 sandbox tests, no skips. These overlap. Each run
  produced four SciPy warnings. The [before](hashes-before.json) and
  [after](hashes-after.json) hash reports are identical. This lane did
  not evaluate production CI. Measured validation is unverified.
  Reproduce with the [science recipe](../lab161/reproduce-science.sh)
  on cbc995a, complete history and the [tested environment](pip-freeze.txt).
- The previous [b9220b5 example](../lab161/exchange.json) correctly
  [fails exact replay](previous-refusal.txt) after source changes.
  The [frame comparison](transition.json) covers all presets and the
  browser fork. All sampled frames agree. The closed calcite result
  changes identity, provenance, ladder and receipt details. Each phase
  now carries the source domain, standard-state basis and verdict.
  [Calcite evidence](https://github.com/femboy2112/SmartChem/blob/c52091c1bf1a3f50e03f760b37aa73c10015f24a/docs/research/vitriol/basis/README.md) ·
  [Reference mutations](https://github.com/femboy2112/SmartChem/blob/c52091c1bf1a3f50e03f760b37aa73c10015f24a/docs/research/vitriol/integrity/README.md).

These records concern the integrated checkout. The [narrower workbench
branch](../workbench/README.md) has distinct source and record pins.
