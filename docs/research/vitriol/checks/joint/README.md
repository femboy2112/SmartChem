# Reproduce the earlier preview

Use [926d0cb](https://github.com/femboy2112/SmartChem/tree/926d0cbfec4c599d6a0f088cc152b2953fadd977) with this receipt. The [new example](../series/README.md) uses the source drift guard.

[Exchange record](exchange.json) is the unedited output from the CLI at
`09521c18e7c5fa250b98f6027ac9d2f338bc770b`. The research preview adds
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
  --pin 9ce1ec4e69e8f5653e14162bd022221580baa239f56c79c46bdecb4970f2ec85 > "$t/replay.json"
cmp "$d/exchange.json" "$t/output.json"
cmp "$d/exchange.json" "$t/replay.json"
```

The byte hash of the CLI file including its newline is
`47f6b66e175a1baaf9037de39a4cd9695723569f7c64eff722385724817dab5c`.
The pin passed to replay identifies the content excluding the record digest
field. These are different checks. Neither authenticates the file's author.
The browser and CLI produced the same record pin. Cross-platform numerical
differences or changed source can prevent exact replay. Re-run a demo to
create a new record under the current versions.

[Browser pins](joint-browser.json) · [Run log](joint-browser.txt) ·
[Workbench](workbench.png) · [Compiler](graph.png) · [Mobile](mobile.png).
The 422 entry is the expected forged-record refusal. Reproduce with the
[browser instructions](https://github.com/femboy2112/SmartChem/blob/72486323756be573601c8df9d82e23e17f853493/experiments/vitriol/README.md).

The earlier preview at `b2ba5cf36f1711a6f6d8cc8d8863a793b43f5da9` used
the same example before the component-label and reservoir checks. The
specification and full modeled output compared equal. Only the source and
record digests changed. Keep records with their matching source. The
[earlier CLI file hashes](cli-files.txt) and [archive verification](initial-archive.json)
refer to that earlier code.
