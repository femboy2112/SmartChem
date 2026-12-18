# Main after the joint integrity merge

[1f195f4](commit.txt) · [Python and dependency pins](install.txt) ·
[with Playwright](freeze.txt). The [setup script](fresh-merged.sh) records
the original workstation paths. It used a fresh environment and an
extracted source archive. The [terminal transcript](main-1f195f4.log)
records the source installation and journal exercise. The [series run](roundtrip.txt)
compared an interrupted plan to independent replay. The two-member
journal [first checkpoint](first.json), [final](final.json) and
[verified result](checked.json) use the [plan](plan.json) and [initial pin](initial.json).

The first combined shell command returned 1 after producing a
[browser report](browser.json) and [HTTP transcript](browser.txt).
The exit cause was unresolved. An independent [byte check](checks.txt)
confirmed browser download, CLI exchange and replay, fork and journal
results. A [second run](browser2.json) with [request trace](browser2.txt)
completed successfully. [All three comparisons](browser-verified.txt)
passed. From the clean source checkout with the stated environment use

```bash
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
python -m experiments.vitriol.e2e --out ../browser2 > ../browser2.json 2> ../browser2.txt
cmp ../browser.json ../browser2.json
cmp ../browser/davies.json ../browser2/davies.json
cmp ../browser/fork.json ../browser2/fork.json
```

Reproduce from a new source extraction to avoid journal reuse.
These UI and replay checks are separate from the hosted jobs.
