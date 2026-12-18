# How much moved or reacted during one step?

Use a completed **Synthetic tracer** in [Spatial](http://127.0.0.1:8765/field).
In **Evidence & numerical checks** select **Bound step amounts**. Choose
a recorded frame and a cell or face in the result. The selectors move
the grid and timeline too. **Export intervals** saves the full certificate
verbatim. Save the original field record separately and keep its trusted
SHA-256 outside the notebook.

Try the example's valve between cells 5 and 6. The end of stage 1
has zero net A and B transfer through the closed valve. Select the start
of stage 2 at the same time. Its instantaneous flux may have changed,
but no step ends on that side of the switch. Advance one frame for the
first interval with the valve open. Switch to a reactive cell for the
two opposing conversions, solid release, and external inlet and exit.
A one-cell field has the same cell channels and no internal face.

## Interpreting the table

* A face reports **net** mol of each mobile tracer. Positive follows
  the selected tail to head orientation. The direction column reports
  the reverse for a strictly negative interval. A two-sided interval
  containing zero cannot establish direction. A singleton zero certifies
  zero net amount and says nothing about opposing microscopic motions.
* A cell reports the gross, nonnegative reaction amounts in each named
  direction. Equal opposing amounts can coexist with zero net change.
  Boundary amounts are positive into the cell and negative out of it.
  “Includes zero” leaves a nonzero amount unresolved even if the channel
  is constrained to one sign.
* The endpoints are closed. The decimal display round-trips to each
  original binary64 value. The JSON contains the precise wire spellings,
  exact represented sample clocks, source pins and work limits. Extra
  digits encode numerical bounds within the model. Parameter uncertainty
  is unknown. No measured validation follows.
* The [reference calculation](../integrals/README.md) integrates the
  unsplit finite-volume equations, including simultaneous reaction and
  transport. The other inspector, [Reconstruct transfers](../transfers/ui.md),
  needs an identifiable native transport substep and still refuses
  monolithic runs with reactions. Neither inspector records hidden solver
  accumulators. A difference from the reference is possible even on the
  same input.
* A budget refusal gives no displayed amounts. The complete
  INCOMPLETE_REFERENCE receipt can still be exported. Failed validation,
  cancellation and a fork clear any prior step certificate.

## Independent verification

From a trusted [source checkout](../../../../experiments/vitriol/README.md),
run this command with the original native field JSON and externally
retained pin. Compare the output with a browser download from that run.
The CLI adds one final newline. Only compare against the same source,
runtime and represented inputs.

```bash
python -m experiments.vitriol field-integrals record.json --pin "$pin" > check.json
python -c 'import pathlib as p; assert p.Path("check.json").read_bytes() == p.Path("download.json").read_bytes()+b"\n"'
```

The browser hashes the original canonical bytes without the certificate
hash field, checks the record, spec, model and field source against the
selected run, and validates cells, faces and signed interval shapes before
display. It uses local Web Crypto. A valid self-hash does not prove origin.
A trusted local worker and server remain essential. Imported records are
replayed by Python. No downloaded interval table serves as input authority.
Call `integrals.verify(spec, record, receipt, expected_sha256=pin)` in
Python to recompute and compare a supplied receipt. Check status separately.

## Local acceptance

The [controls](controls.md) were recorded before implementation. On
[baseline](baseline.txt), the supervised CLI had no field-integrals
operation. The initial [Python](worker-first.txt) and [Chromium](browser-first.txt)
runs passed at desktop and phone widths. A subsequent [tablet challenge](tablet.txt)
exposed a 547 px table in a 435 px panel on an 801 px screen. The table
now uses the panel's available width to decide when to stack numeric
endpoints.

[Chromium on 5845f46](browser-final.txt) used two real loopback workers
for the same monolithic scene at 1390 px and 390 px. Each produced the
same 6,277-byte certificate as Python. The screen-width probes covered
320, 390, 671, 801, 880, 1000, 1101 and 1390 px. A separate worker checked a
one-cell scene. An HTTP 422 on the separate reconstruction action is the
expected refusal to invent a monolithic substep.

![Net A moves from cell 1 to cell 0 while net B moves the other way](face-1390.png)

[Phone view with the signed exit at cell 2](cell-390.png)

Browser-only fault controls intercepted a response for another record,
a corrupt digest and six rehashed invalid receipts. The incomplete case
used a Python certificate with a test-only product budget of one, served
to Chromium through a one-request test route. The local server's worker
limits remain unchanged. No numerical bound is inferred from those
presentation checks.

[Cross-check against the earlier fresh install](prior.txt) used the
previously retained tracer record pin from source
870a44f0abdb16f3d174865664fc69c8feb3fb62. Native replay, the prior
reconstruction and the new supervised interval export all matched the
corresponding old CLI files byte for byte. This comparison covers the default
tracer example only.

The three new worker, HTTP and CLI cases passed under
[Python 3.10](python310.txt) and [3.12](worker-final.txt). The
[combined regression](combined.txt) passed 110 tests, including those three cases. Run
from the checkout root with the optional Playwright and Chromium
dependencies for the browser test.

```bash
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
python -m pytest -q -rs --tb=short experiments/sandbox_foundation/tests/test_vii_{integral_ui,integrals,transfers,field,field_bound}.py
python -m experiments.vitriol.integrals_e2e --screenshots /tmp/step-amounts
```

These checks use one Linux host. They test dispatch, presentation and
replay of the admitted tracer reference. Physical accuracy and empirical
qualification remain separate questions.

## Selective workbench branch

The review base ce291c6fc61b126451e441aade549c612860bc0a includes the
repaired #206 stock path and the #209 integral engine. Before enabling
the inspector, [eight workflows](bench-two.log) and 50 focused tests
passed on e6e6ed5 after a [session interruption](bench-two-interrupted.log).
Then [67 focused tests and both spatial browser workflows](bench-final.log)
passed on 310eb499f2fb556034876f229124d7d8c2b337cb. The focused sets
overlap. The [first](bench-two.sh) and [second](bench-final.sh)
scripts record invocation order, paths and CPU limits. These runs
concern the selective UI stack. The combined source preview also has
the newer metrology and Linux journal.
