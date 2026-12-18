# Analytical limits and delegated field records

Review target `8a78a6f17ca88c3fc910fd90f050d5804c9c2424`.
The reviewer contributed to the original bridge and geometry code.
The independent checks below use explicit decimal arithmetic, deliberately
misrouted jobs, and a real browser. They cover two narrowly defined defects.

## Findings

1. At 0.1 L the binary64 product of 0.025 and volume admits a stock
   5 × 10⁻¹⁸ mol/L above the decimal limit. At 0.142 L it excludes the
   legal endpoint. Previously the first stock was refused by the world
   compiler but accepted in the native liquid field, including its pH
   enclosure. The enclosure concerns a model calculation and cannot
   establish that the declaration was admissible.
2. A valid sibling solve could supply unrelated fields to geometry
   or to aqueous speciation. Even swapping acid between two cells
   preserved the global totals. With the injected dispatcher, the
   accepted world reported zero in a cell requesting 0.01 mol at
   time zero, and replay by the same dispatcher reproduced the error.
   No such spontaneous substitution was observed in ordinary solves.

The [probe](probe.py) and [before and after output](probe.txt) use
the same inputs and distinguish the admission error from the injected
faults. [Controls](controls.md) describe the cases.

## Changes and limits

At `ca5c2faa4545fea75b1222c7fca35bfec89f0926`,
`experiments/vitriol/instrument.py` checks every A and B input by
comparing 40 times the exact decimal amount in mol to cell volume in L.
The geometry adapter also checks the exact dimensional volume before
acceptance. Unit-scaled worlds still have their own original-stock
check. Both declarations must satisfy the limit if projection changes
a decimal. The separate tolerance for computed samples stays unchanged.
Use `world.decode` for external bytes. Python cannot recover digits
discarded before a float reached it.

The prior world verification now lives in `instrument._child`.
Geometry, aqueous speciation and world execution each freeze the
expected bytes, send a private copy to the solver and verify the child
input, source, disposition, uncertainty, empirical status and full record
digest. Aqueous annotations use a private copy of the checked record.
These checks assume trusted processes and source files. They cannot
detect a solver that fabricates a coherent result for the correct input
or prove numerical, chemical or empirical validity.

At `ef2d33c347c1b26db295551c5899c95438ac8a7a` the browser uses integer
decimal coefficients and aligned exponents for the same limit. The
worker remains authoritative. [Original Chromium failure](brush-first.txt)
and [targeted retest](brush.txt) cover the first excess and exact
endpoints at widths of 1390 and 390 pixels after repair. The original
probe stopped at the first desktop endpoint. The test was added to
the spatial workflow. Only its [focused runner](brush.py) was run here.

## Reproduction

The [first run](first.txt) at `01c0493` included two fixture errors.
Integer zero in the test differed from the compiler's floating zero
in the pinned bytes. After matching the fixture to the compiler,
[20 failures and two passes](red.txt) remained at `7612052`.
Only trailing spaces were stripped from the two failure logs.
Original SHA-256 values were
`be073f8d794d95576456aaa2623f75cee4ceff72c21db290f493afffa5d3e3ec`
and `3c11385507a723b47752878d04224946269ec76ba64061623c0b447c0563af74`
in that order. [Backend retest](retest.txt) covers 200 tests on Python
3.12.14 plus the new 22 on Python 3.10.22. The browser changes were
separate from the backend suite.

From the checkout root with the source environment active, use Bash.
For the Python 3.10 control run select only `test_vii_child_bindings.py`.
The runs used one CPU and one numerical thread.

```bash
export PYTHONPATH=. OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1
d=docs/research/vitriol/child-bindings
t=experiments/sandbox_foundation/tests
python -m pytest -p no:cacheprovider -q --tb=short -rs "$t"/test_vii_{child_bindings,instrument,geometry,world,world_hostile,bridge,acidity,catalog}.py
python "$d/brush.py"
python "$d/probe.py"
python "$d/fixtures.py"
```

Run the last two scripts also against an archive of the review target.
Set `PYTHONPATH` to the archive root. The [fixture script](fixtures.py)
prints catalog, core source and demo hashes, followed by one row per
example containing the declaration hash, payload hash and record pin.
For the bridge, the payload is its projected world. For each world it
is the complete child result. [Baseline](before.txt) and [repair](after.txt)
agree on all eight declarations and payloads, the full tracer record,
the catalog, the core source digest and demo declarations. Geometry,
liquid, bridge and world pins change because they include changed source.
Keep prior records and their exact source for historical verification.
Generate new receipts from independently admitted declarations after
upgrading. No source pin was relaxed and no release is qualified here.
