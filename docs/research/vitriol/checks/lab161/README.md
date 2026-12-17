# Try the integrated lab

Use [source b9220b5](https://github.com/femboy2112/SmartChem/tree/b9220b5141eb6281cdaf18e12190d3c3c73f43c6)
or the same kernel and runtime. The [lab guide](https://github.com/femboy2112/SmartChem/blob/72486323756be573601c8df9d82e23e17f853493/experiments/vitriol/README.md)
covers setup and the controls. The research modules require that source checkout.
Only the production compiler is in the 1.x wheel.

1. In **Carbonate exchange** choose **Save**, then **Fork**. Change the
   activity model from Davies to Ideal. Keep the vessels and stock fixed.
2. Run and inspect **Time series**, **Phases**, **Conservation** and
   **Evidence**. Switch between the concentration and activity pH traces.
3. Choose **Export comparison**. A fresh profile can import the pair.
   Both experiments must pass local replay. A changed second record
   leaves the first view untouched.
4. Try the [single run](exchange.json) or [paired example](comparison.json)
   in **Import**. For the paired example the E2E script deliberately
   changes **both** A's volume and the activity model. Use step 1 to
   isolate the model choice.

[Workbench](workbench.png) · [Compare](comparison.png) · [Small screen](comparison-mobile.png)
· [Formal graph](graph.png) · [Browser run](browser.json) · [Server log](browser.txt)

## Verification

A [fresh installation](install.txt) from a Git archive of b9220b5 used
CPython 3.12.14, Linux x86-64, NumPy 2.5.5 and SciPy 1.18.1. The CLI
example is the unmodified output with its final newline. The browser
export omits that newline. All JSON values and the canonical record hash
match. Compared with the [previous example](../series/exchange.json)
only the runtime version, source hash and record hash changed.
Use the [migration guide](https://github.com/femboy2112/SmartChem/blob/72486323756be573601c8df9d82e23e17f853493/docs/research/vitriol/simulation-compatibility.md) if moving
to a different kernel or platform. Archive the original files.

```bash
d=docs/research/vitriol/checks/lab161
t=$(mktemp -d)
python -m experiments.vitriol demo 1 > "$t/input.json"
python -m experiments.vitriol run "$t/input.json" > "$t/output.json"
python -m experiments.vitriol replay "$d/exchange.json" \
  --pin 6fedb0ce56147bf65b7947cecc7da46aee07b8c4662126eba00696fe0630dbee > "$t/replay.json"
cmp "$d/exchange.json" "$t/output.json"
cmp "$d/exchange.json" "$t/replay.json"
```

[Independent decimal checks](liquid-checks.json) use the [same four
scenarios and limits](https://github.com/femboy2112/SmartChem/blob/72486323756be573601c8df9d82e23e17f853493/docs/research/vitriol/lab/liquid-control.md) as #191. The conditional
liquid projection is a software check. It says nothing about the accuracy of
the exchange rates. An empirical experiment remains unqualified.

The [restart script](https://github.com/femboy2112/SmartChem/blob/72486323756be573601c8df9d82e23e17f853493/docs/research/vitriol/series/reproduce.sh) originally assumed a Git
working tree. The [completed restart](roundtrip.txt) used the corrected
script from a1fa40f over the same b9220b5 archive. The three-member plan
and all observations matched after copying and resuming the first member.
[Marked search checks](marked.txt) used
`PY="$(command -v python)" scripts/run_suite.sh tests/test_{principia_*,vitriol_*}.py`.

## Workbench PR evidence

The narrower #191 source at e9ea670 excludes the additional kernel branches
and series in this preview. The [test merge and PR head](test-merge.txt)
shared a tree. [PR science](pr-science.json) and [direct science](direct-science.json)
both passed. The [PR](pr-science-logs.json) and [direct](direct-science-logs.json)
extracts show 1,623 sandbox cases and 79 overlapping designated cases,
no skips, four SciPy warnings in each run.

## Reproduce the integrated checks

Use a full checkout at b9220b5 with history, a fresh 3.12 environment
and the hash-locked reference solver from the science workflow. See
[versions](pip-freeze.txt). The [shell recipe](reproduce-science.sh)
replaces the local absolute environment paths in the command used here
with the active Python environment and a fresh output path.
[Counts and warnings](run.txt) · [JUnit hashes](junit.sha256) ·
[Lane receipt](science-receipt.json). The designated subset overlaps the
full sandbox. Both runs include the calcite comparison's four SciPy warnings.

```bash
bash docs/research/vitriol/checks/lab161/reproduce-science.sh "$(mktemp -d)/checks"
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python -m experiments.principia_marked_benchmark
```

Use the [raw timings](marked-index.json) for first and repeated calls,
including the small regression. These timings on a shared CPU are
observations. They establish no guaranteed speedup on another machine.
