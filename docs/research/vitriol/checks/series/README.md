# Verify the laboratory preview

The unedited [exchange record](exchange.json) comes from the integrated source
at [59b833f](https://github.com/femboy2112/SmartChem/tree/59b833f120f117bed30810d45875c5044d798572).
CPython 3.12.14 on Linux x86-64, NumPy 2.5.5 and SciPy 1.18.1. The SHA-256 of
the whole CLI file with its newline is
`7299ab825f4db735bf65aeb78dcd37c7002a7557c5f3869a199ece48901a67a5`.
The verification pin covers the canonical content with the digest field
removed. Neither pin proves authorship. These are modeled trajectories with
assumed parameters and unverified physical accuracy.

```bash
set -eu
d=docs/research/vitriol/checks/series
t=$(mktemp -d)
python -m experiments.vitriol demo 1 > "$t/input.json"
python -m experiments.vitriol run "$t/input.json" > "$t/output.json"
python -m experiments.vitriol replay "$d/exchange.json" \
  --pin 59ddb99dd6b2c063d00e4ed092e7666ce68e8e4054d28b3a750789cfb1987c32 > "$t/replay.json"
cmp "$d/exchange.json" "$t/output.json"
cmp "$d/exchange.json" "$t/replay.json"
```

At this revision, the specification and entire result compare equal to the
[previous example](../joint/exchange.json). The only changes in verification
metadata are the source and record hashes after adding source checks.
A changed installation or numerical platform may refuse exact replay.
Use the [migration draft](../../simulation-compatibility.md) in that case.
Use [the series guide](../../ensemble.md) to pause and restore a set of
experiments. Each numbered member can be imported by the browser.
