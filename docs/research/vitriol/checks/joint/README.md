# Reproduce the preview

[Exchange record](exchange.json) is the unedited output from the CLI at
`1ead836cf65ee010212900aea7740fb70acf451d`. The research preview adds
documentation without changing the scientific source stamp. The record
uses assumed parameters. All calculations are synthetic. Empirical validation
is UNVERIFIED. This file was produced on Linux x86-64 using CPython 3.12.14,
NumPy 2.5.5 and SciPy 1.18.1.

From the preview repository root with the environment above, try the following.

```bash
set -eu
d=docs/research/vitriol/checks/joint
t=$(mktemp -d)
python -m experiments.vitriol demo 1 > "$t/input.json"
python -m experiments.vitriol run "$t/input.json" > "$t/output.json"
python -m experiments.vitriol replay "$d/exchange.json" \
  --pin 5fdc32d937663b27236ea2ad7a1b52b6c3698a65f0ebb8e54d684ce43965e97c > "$t/replay.json"
cmp "$d/exchange.json" "$t/output.json"
cmp "$d/exchange.json" "$t/replay.json"
```

The byte hash of the CLI file including its newline is
`eced5ecd4fe527d65b30f12eedb4fea3b5a13d932ad36dbc0196d11edc2a2085`.
The pin passed to replay identifies the content excluding the record digest
field. These are different checks. Neither authenticates the file's author.
The browser and CLI produced the same record pin. Cross-platform numerical
differences or changed source can prevent exact replay. Re-run a demo to
create a new record under the current versions.

[Browser pins](joint-browser.json) · [Run log](joint-browser.txt) ·
[Workbench](workbench.png) · [Compiler](graph.png) · [Mobile](mobile.png).
The 422 entry is the expected forged-record refusal. Reproduce with the
[browser instructions](../../../../../experiments/vitriol/README.md).
