# Spatial laboratory

This source-only preview adds an editable field to the [local workbench](../../../../experiments/vitriol/README.md).
Start it from the checkout with the workbench dependencies installed.

```bash
python -m experiments.vitriol serve
```

Open [Spatial](http://127.0.0.1:8765/field). Chromium loads a tracer experiment and requests a run from the local SmartChem worker. The initial view shows the final recorded frame. All three examples below use synthetic inputs. Keep empirical support and uncertainty separate from the fact that a record replays.

## Explore a valve switch

1. Select the diamond between cells 5 and 6. The inspector reports instantaneous face flux in mol/s. Positive points from the lower-numbered cell to the higher-numbered cell. Cell numbers start at zero in the upper left and increase to the right, then down. An ordinary open face can show a flux arrow for A or B. Select a valve to see its signed flux.
2. Scrub to frame 4. Read the stage end at 2 s. Step once to frame 5, the second stage start at the same time. The state is continuous. The newly open valve can change the instantaneous flux. The unsplit reference transfer is in mol over the **whole stage**.
3. Choose solid S or grain count. Select cell 11. The inspector includes the exact rational remainder in mol. A grain represents 1/1024 mol of immobile S. S can dissolve to A. There is no grain motion or precipitation model.
4. Play or pause the recorded samples. Dots use the recorded times, so duplicate times can overlap. The color scale spans all frames of the current run for the selected quantity. Small labels are rounded. Select a cell for more digits or export for the worker output.

## Build your own compartments

Open **New grid**. Set the dimensions and press **Create empty grid**. This explicitly clears the previous draft geometry, boundaries, schedule and initial stock. The rates and volume remain editable. A single cell is a well-mixed compartment.

1. Try three columns and two rows. Enter a cell volume of 0.8 L and a step size of 0.25 s. With **Paint**, set A to 0.01 mol in cell 1 and S to 0.002 mol in cell 5. Painting **sets** the specified entry. Enter zero to clear an entry. A source declares an A input in mol/s. A sink declares an A removal coefficient in L/s.
2. Use **Reaction** to toggle reversible A ⇌ B conversion at cell 1. **Transport & kinetics** controls first-order rates and pairwise exchange. These are illustrative tracers. No rate follows from a compiler candidate.
3. Select **Wall**, then the face between 3 and 4. Add a **Valve** between 0 and 1. Use **Open face** to remove a barrier from every stage. Valves start closed. Add a second stage, set it to three steps, and check its valve. Use **Run draft**. **Cancel** discards a pending job. The last completed result remains available.
4. Use **Save frame**, then **Fork**. Change the amount of A at cell 1 and rerun. Compare the selected value to the orange reference at the same recorded event. The displayed difference is current minus reference. Changing grid size, step size, event sequence, source or model family prevents alignment.

**Draft setup** always edits the draft. Switching between **Edit draft** and **Result** preserves both views. The toolbar always acts on the last completed result, even while you edit. **Fork** replaces the draft with a copy of those inputs. **Load example** replaces the draft with an admitted example. On small screens use **Experiment settings** below the map. Large scenes scroll inside the map. Cells, faces and the timeline have keyboard controls.

## Compare two equilibrium descriptions

Choose **Load example → Acetate mixing**, then **Run draft**. Choose **Fork**, switch the draft model to **Acetate · Davies** and rerun without changing any other input. Inspect the pH activity and pH concentration entries separately. The map also offers ionic strength, monovalent activity coefficient, charge residual and local species concentrations.

Here A and B are analytical totals for acetic acid and paired sodium bicarbonate. Bulk mixing transports totals at equal exchange conductances. Local equilibrium is instantaneous. Heat flow, gas escape, solid chemistry, species-specific ionic transport and external sources are outside this model. A change in modeled pH between descriptions cannot establish which prediction is closer to measurements.

## Scope, evidence and recovery

The editor admits up to 36 cells with at most 8 along each axis, four stages and 24 total steps. Temperature is fixed at 298.15 K. A cell can hold 0.1–2 L. A step spans 0.01–2 s. Nonzero stocks and rates below 1e-8 in their declared units are outside the numerical guard. The aqueous stock limit is 0.025 mol/L per component. The worker checks the full specification. Its time and one MiB record limits can still refuse an otherwise admitted job.

**Evidence & numerical checks** includes stage balances, source and model identifiers, solver and tolerances. The state discrepancy compares sampled amounts against the independent affine reference. It gives no bound between samples, on spatial truncation, on local pH error or on physical prediction. The reference transfer is a separate calculation from the split trajectory.

**Save frame** stores a completed record and its viewing index in local browser storage, one position per record, at this hostname and port. **Notebook** recomputes the record before opening or comparing it. A viewing checkpoint cannot recover interrupted solver work. Use **Export** to keep a portable copy of the current result before closing the page. Export each comparison member separately. Import one, save it, import the other and choose **Compare** beside the saved identifier. Import and notebook loads preserve unsolved draft inputs. A failed replay leaves the last result intact.

Use a trusted, matching source revision and numerical environment for replay. The browser requests full recomputation and checks saved identifiers. A file can contain a different valid experiment and a self-consistent identity. To require a particular result, keep its full SHA-256 separately and use the CLI.

```bash
python -m experiments.vitriol field-replay record.json --pin "$RECORD_SHA256" > checked.json
```

## Check a sampled tracer error bound

For a completed **Synthetic tracer** result, expand your investigation beyond the floating discrepancy with **Check error bound**. The worker replays the original record and computes the [switched affine enclosure](../trajectory/field.md). Use **Cancel check** to stop. No certificate is attached to an aqueous experiment.

* **ENCLOSED** displays the largest absolute amount error bound over A, B and S across all cells and all reported samples. The timeline shows the bound at the current sample. These numbers are in mol even if the heat map shows concentration. No tolerance verdict follows.
* **INCOMPLETE_REFERENCE** reports a resource or numerical limitation without a bound. A refused or cancelled request creates no receipt.
* **Export certificate** saves the separate worker response. The displayed upper values are round-trippable binary64 numbers. The certificate includes an exact rational value at each sample. Return to the draft or load a different record to clear the check. Keep the experiment and certificate together. Use the same source and independent experiment identifier to recompute.

```bash
python -m experiments.vitriol field-bound record.json --pin "$RECORD_SHA256" > recomputed.json
```

The CLI writes a trailing newline. Compare parsed certificates using the matching environment. The enclosure concerns the same unsplit finite-volume equations at declared sample times. The measurement, continuous-time, concentration, flux and spatial discretization questions remain separate.

## Exercise the editor

With Playwright and Chromium installed in the development environment, run the [frozen controls](scope.md) against a temporary loopback server. The command saves desktop and phone screenshots in a directory you choose.

```bash
OPENBLAS_NUM_THREADS=1 python -m experiments.vitriol.field_e2e --screenshots /tmp/smartchem-scenes
```

The probe also reports slider event and synchronous layout durations across three passes over the initial tracer record. The timings exclude simulation, network and display compositing. They characterize this browser process only.
