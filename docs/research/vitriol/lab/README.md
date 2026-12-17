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
