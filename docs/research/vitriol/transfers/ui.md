# Signed transfer inspector

## Acceptance before implementation

At `83a6261dc71f6e31a0dd9685b0c3cb46325cc107` the Spatial page
has no field-transfers request. Its face inspector already presents sampled
flux and the full-stage reference. Preserve both.

Use the real loopback server, Chromium and the existing switched 3 × 2
fixture in `experiments/vitriol/field_e2e.py`. Require all of the following.

* Only request a diagnostic for a tracer record, on explicit action. Pass
  its original wire bytes. Require a successful history tied to the record
  and matching steps. A stale response must leave no attached result.
* On a selected face distinguish instantaneous mol/s, reconstructed signed
  net mol in the transport subflow ending at the sample and the full-stage
  unsplit reference in mol. Verify zeros at closed faces and a negative
  transfer against the indicated orientation. Show signed external ports,
  the dense comparison and the diagnostic scope.
* At the switched stage start show no inherited step, even at the preceding
  end time. Export exactly the server history, independently reproduce its
  bytes with the Python API, and clear it on a fork or replay.
* Preserve the original field record across cancellation or refusal of
  simultaneous reaction and transport. Hide the diagnostic for aqueous
  projections. Check desktop and phone widths for overflow.

These checks exercise presentation and record binding. They cannot
establish model accuracy, an integration error bound, gross throughput or
empirical agreement.

## Using the inspector

Run a synthetic tracer in **Spatial**. Under **Evidence & numerical checks**,
select **Reconstruct transfers**. Pick a grid face and move the timeline.
The three readings answer separate questions.

| Reading | Interpretation |
| --- | --- |
| Instantaneous flux (mol/s) | Signed sampled rate at the current face conditions. |
| Reconstructed net transfer (mol) | Inventory-gradient reconstruction over the transport part of the step ending here. At a stage start there is no ending step. |
| Unsplit reference (mol) | Signed affine reference over the entire selected stage, including any part later than the selected sample. |

Positive face amounts follow the displayed tail-to-head arrow. Positive
ports enter the cell. The all-faces table highlights the selected face.
External ports highlight the inspected cell. Hover over amounts for their
full numeric values, or use **Export history** for the original worker
JSON with its record, model, source and history digests. The original record
can still be exported separately. The [derivation](README.md) explains
the gradient assumption, component defects and same-solver dense comparison.
Simultaneous monolithic reaction and transport cannot provide the required
transport-only inventories. A transport-only monolithic solve is admitted.

## Local browser verification

The test overlay uses server and worker commit
`2a23ae50a81fa2b4ae6b9d43461654cf0554c7b0` with exactly
`experiments/vitriol/web/field.{css,html,js}` and
`experiments/vitriol/transfers_e2e.py` from
`193aadb5f08d69ff0174cf149a328db6143771cd`. The acceptance criteria
preceded implementation at `b0c40839c387466b6a2264fec71965248f689e79`.
Linux x86-64, Python 3.12.14, NumPy 2.5.5, SciPy 1.18.1, Playwright
1.66.0 with system Chromium. Reproduce from a checkout containing both
changes.

```sh
export OPENBLAS_NUM_THREADS=1
python -m experiments.vitriol.transfers_e2e --screenshots /tmp/transfer-check
python -m experiments.vitriol.restart_e2e
```

One development run stopped in the test driver after the simultaneous
reaction refusal. It tried to fill a hidden rate input. The driver now
expands the kinetics panel before setting rates to zero.
The first complete desktop and phone pass
(`3bc7383c5b9f02eb184f350d1a482626746e3784`) used horizontally scrollable
tables. Visual review at 390 px showed the dense column outside the
initial view. The subsequent change groups amounts into pairs on narrow
screens and checks each populated table for horizontal overflow.

The live worker received the original JSON bytes. The test also routes
one response deliberately to a real reconstruction for another record to
test rejection of stale data. For successful requests it compares exact
download bytes with the HTTP body and a fresh direct Python reconstruction.
This checks two entry points into the same implementation. Browser
cancellation checks record preservation and no result acceptance. It
does not time process termination. All records are synthetic or modeled.

On face 0 → 1 of the switched fixture, frame 4 has a closed valve and
zero step transfer. Frame 5 is a stage start at the same time, 1 s.
Its sampled flux is negative for A, but no step ends there. In frame 6
the inspector displays approximately −0.00102853 mol/s for A, a net
−0.000301238 mol of A over step 5 and −0.000692085 mol of A for the
full stage 2 reference. The different intervals matter even where the
flux sign agrees.

Both final commands exited 0. Chromium widths were 1390 and 390 CSS px.
The expected 422 for the simultaneous run left its field export unchanged.
The following is test stdout, excluding HTTP access logs on stderr.
Labels for tracer and acetate are field record digests. Labels for
Strang and monolithic are history digests.

```text
Chromium 156.0.8078.79
tracer e45b7980576f318b381fbdc997ec26d7038c289b40a9e12316199270a850db0e 22476 bytes
strang 89f80318722aa707b42b4eb9fa2586d783ba1da9e8a836aa1e75f60344037655 19174 bytes
tracer b85d61eefc9214d96e647f0a8dbd7dd1999f8cba1a6c89adc804219723005bdd 22504 bytes
tracer 9c860c0318f1fff8a5913a1796a26184ff08a994742e1fd0f2f5a1338658022a 20836 bytes
monolithic 12484eaf1500f351c22e95f4beabde4b89f22045a6f66d177997d1a8d397a8e6 17729 bytes
acetate-ideal 65acd9d33b7ab6ae57e39ee44debcb3610a83c6d8f611cb85d35d03a9a19a648 96900 bytes
strang 89f80318722aa707b42b4eb9fa2586d783ba1da9e8a836aa1e75f60344037655 19174 bytes
Signed transfer inspector passed.

Chromium 156.0.8078.79
paused 1 2059157f92f82cd5fb420994c1ee83e64eb3eb4fbff76a15f074f160deee6320 3317 bytes
paused 2 040a07e3c9ade19b5a273378095f3efe14c754c9bc2fdb5f376dad606492c7fa 5337 bytes
complete 199983ba3bab3ba77bfbb5c93e66d60bc929001de7eaf0a25c82df7d990e1504 41770 bytes
Stage recovery controls passed.
```
