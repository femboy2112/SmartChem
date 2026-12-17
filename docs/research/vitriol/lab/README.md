# V2 and V5 • Workbench evidence

[Run the lab](../../../../experiments/vitriol/README.md) from a source checkout. The physical and formal paths remain distinct. The experimental record API uses the compiler's resolver to recheck every initial composition and charge. It uses the existing typed simulation builders for physical execution. It cannot turn a proposed formal reaction into a kinetic law.

## Discriminators

- The first implementation let a negative trace pass through the numerical-execution rung. In the one-step exchange control a 10⁻¹⁶ mol initial solid inventory dipped below zero by more than the entire initial amount. A second control substituted a refused phase. The wire also silently converted a tiny negative JSON exponent to zero. All three tests [failed before repair](lab-trace-red.txt). Commit `1020995639740dc5512d5a22e9335d2823234f9f` carries the corrected predicates and tests. The per-slot control includes a larger, resolved dip that previously masked the trace.
- [Browser runner](../../../../experiments/vitriol/e2e.py) and web code at `cde4d8e326e78f60096e610d32e599e7c5202d20`. The first run used the byte-equivalent working tree while the commits were being split. CPython 3.12.14, NumPy 2.5.5 and SciPy 1.18.1. [Browser and record pins](e2e1.json) and [HTTP transcript](e2e1.txt). Status 422 is the expected rejection of a record with forged empirical status. The probe also compares the original export against both the reimport and the previous record after a cancellation. The model and geometry are both varied to exercise editing. That fork does not isolate the effect of the activity model.
- [Python 3.10.22](python310.txt) ran the 49 new tests with NumPy 2.2.6 and SciPy 1.15.3. The standalone server controls include a 150 kB padded input, rejected origin, unsupported model, cancellation and exhausted wall budget. No hardware interface is provided.
- Exact replay here means re-execution under matching pins with identical canonical results. This is a consistency check against a trusted implementation. The preliminary calculation at doubled resolution is a numerical comparison within the same model. No independent or measured accuracy verdict follows.
- Remaining work includes broader supported materials, explicitly linked marked events and kinetics, generalized pause and resume, a signed distribution, a stable migration contract and empirical qualification. The V1, V2 and V5 exit gates remain open.

## Recorded views

[Desktop time series](workbench.png) · [formal graph](graph.png) · [narrow viewport](mobile.png)

## Impacted regression suite

[CPython 3.12 output](impact.txt) includes the new tests. Run this command in Bash.

```bash
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python -m pytest -p no:cacheprovider -q -rs --tb=short experiments/sandbox_foundation/tests/{test_vitriol*,test_sim_api*,test_xxiv_sim*,test_xxii_s3*,test_xxiv_p0*,test_xxv_reactive_grid*,test_xxv_standard_state*}.py
```

## Clean checkout and competing histories

In a clean detached checkout of `cde4d8e326e78f60096e610d32e599e7c5202d20`,
a fresh CPython 3.12 environment with the editable source, dev extras and
Playwright reproduced the two earlier record hashes. [Receipt](e2e-fresh.json)
and [transcript](e2e-fresh.txt).

After advancing that checkout to `6de53167fb51b3885a06f148c9b18734c68630d7`,
the [final probe](e2e-final.json) also exercised the compiler stock and work
controls. With water, a cap of 12 admits a direct transfer and a two-event
relay. At a cap of 3 the single observed route is an incomplete prefix.
Removing water and restoring the cap of 12 exhausts the depth-two search
with only the direct route. The independent search checker must agree
before any route is displayed. The screenshots above are from this final
run. [HTTP transcript](e2e-final.txt) and [five server controls](server.txt)
including deliberate failure of the checker.

```bash
python -m pytest -q experiments/sandbox_foundation/tests/test_vitriol_server.py
python -m experiments.vitriol.e2e --out browser-check
```

A changed source tree can change the record pin. Never reuse these hashes
to certify a later installation.

## Second review

On the first workbench version the conservation table put total implicit-reservoir change alongside integrated external flux. With a vent and two steps in the first demo, raw O was −0.017649864 mol and external O was −0.000419650 mol. Adding the columns counts vented O twice. The residual O, approximately −0.017230214 mol, agreed with half the H change in this control. The [three red controls](review/solvent-red.txt) require explicit separation of the initial projection, later change minus flux and explicit water. This subtraction includes numerical residuals. Charge remains a separate approximation.

Another control put 5 × 10⁻³²⁴ mol HAc in 2 L while compartment B contained bulk carbon. At t = 0 both A/HAc and A/Ac⁻ were zero. [Four red input cases](review/solvent-trace-red.txt) now fail closed. The input screen refuses a positive amount at or below twice the solver's absolute tolerance in mol. The earlier positivity test still reaches the physical kernel by constructing its simulation spec directly. Chromium can turn the input 1e-999 into zero before transmission, so the browser also checks the typed mantissa.

Commit `17976c714efafeb038b03b473e371946cf9554d4` passed the [58 workbench tests](review/solvent-final.txt) on Python 3.12 with zero skips. Reproduce with `python -m pytest -q experiments/sandbox_foundation/tests/test_vitriol_*.py`. The [browser rerun](review/e2e-review.json) from the isolated checkout at `d055b1f6fc339bc5bf6f6c93c3d361b7905a48b0` includes the updated marked carrier. It used the same editable development environment as the earlier fresh install. The probe now checks the solvent disclosure and confirms that 1e-999 blocks submission while explicit zero remains valid. [HTTP log](review/e2e-review.txt) · [Workbench](review/workbench.png) · [Formal graph](review/graph.png) · [Mobile](review/mobile.png).

## Restart on source changes

At `8bdb708` the [mutation](lab161-drift-red.txt) simulated editing an already
imported file in a running notebook. The unchanged process issued a new
record under the changed source digest. The check from #194 now runs
before integration in this branch too. The [affected suite](lab161-impact.txt)
used the command above with the seven test globs on CPython 3.12.
All 213 passed without skips. Use a fresh process on a trusted checkout.
The check starts when the workbench module imports. It cannot authenticate
a preloaded dependency, stale bytecode, a writer restoring the previous
bytes between checks or code changed in memory.

[Four liquid projections with an independent decimal calculation](liquid-control.md)
exercise both pH conventions, volumes and stage boundaries.
[Browser comparison controls](fork-controls/README.md) cover a second profile,
failed imports, drafts, customized schedules and resizing.
