# SmartChem virtual laboratory

This source-only research workbench runs on your own computer. The 1.x package excludes it. The examples are synthetic scenarios under the repository's MIT licence. They use model constants and provenance from the [sandbox](../sandbox_foundation/README.md). No remote chemistry service, physical instrument or external rendering library is involved.

## Simple mode

After [starting the server](#first-run), open [the Playground](http://127.0.0.1:8765/play)
or choose **Simple mode** on the main page. Try **Warm up**, **Cool down**,
**Take liquid** and **Switch glasses**. Both portions stay available.
The [illustrated walkthrough](../../docs/research/vitriol/playground/README.md)
shows how to save a branch, compare two choices and look up a material.

**Explore paths** shows where a molecule appears as an input or output.
Try a random card, a name, or a formula such as `C6H12O6`. Formulas are
case-sensitive. An atom count alone gives no recipe, structure or prediction.
**Full lab** opens in a new tab. The glass and any unsaved paths remain in
the original tab.

## New in the VITRIOL II source preview

Choose **New world** or open [/create](http://127.0.0.1:8765/create).
Build a [three-cell system from empty stock](../../docs/research/vitriol/composer/README.md),
edit the boundary schedule, then check inputs and run. The
[Python and CLI walkthrough](../../docs/research/vitriol/world/README.md)
includes a changed valve schedule and byte-identical replay. Preserve your
record pin separately. A source change may require the original checkout.

To [carry a formal molecular input into a draft](../../docs/research/vitriol/bridge-ui/README.md),
open **From the compiler** in the initial inventory for either liquid family.
Choose a location and amount. Check the atom map and export the handoff
receipt before applying it. Rate inference returns NO_MODEL. Run the edited
world only after a separate admission check.

Choose **Spatial** for a [grid and valve experiment](../../docs/research/vitriol/scene/README.md).
Try the closed [aqueous experiment](../../docs/research/vitriol/instrument/README.md),
switch between ideal and Davies, then inspect both definitions of pH.
The tracer demonstration uses declared illustrative rates. For its
[sampled error bound](../../docs/research/vitriol/trajectory/field.md), run
`python -m experiments.vitriol field-bound tracer-record.json` on the exported tracer record.

On [/field](http://127.0.0.1:8765/field), try **Run first stage** on a
tracer draft. [Save a checkpoint and resume](../../docs/research/vitriol/field-restart/README.md)
at a valve switch. Inspect a face in the completed field and compare
instantaneous flux (mol/s) to [reconstructed net transfers](../../docs/research/vitriol/transfers/ui.md)
(mol). The reconstruction uses the declared subflows. Simultaneous
monolithic reaction and transport are outside its scope. For that case
the [integrals command](../../docs/research/vitriol/integrals/README.md)
encloses the independent unsplit model amounts, including gross forward and
reverse conversion. The solver did not store these amounts. On equilibrated
liquids choose **Check pH bounds**. The [two checks](../../docs/research/vitriol/acidity/README.md)
separate local numerical error at the reported amounts from propagated
transport error. They do not measure physical error.

Open [/heat](http://127.0.0.1:8765/heat) to edit a standalone
[thermal diffusion scene](../../docs/research/vitriol/thermal/README.md).
Heat and chemical evolution are separate models.

In **Compiler**, select **Fumarate and water**. Change the oxygen label,
handedness, source location and operation. Try removing water or setting
the search budget to zero. Export the verified formal record and use
**Replay file** in the same panel. This [formal provider](../../docs/research/vitriol/provider/README.md)
makes no feasibility or physical prediction. The [Linux recovery guide](../../docs/research/vitriol/recovery/README.md)
covers pinned multi-experiment plans and journal migration.

## First run

An [offline setup](../../docs/research/vitriol/offline/README.md) is
available on CPython 3.12 for Linux x86-64 with a prefilled wheel cache.
For a connected installation from the trusted source checkout, use the
commands below.

From a checkout containing this directory, use CPython 3.12 and a fresh environment.

```bash
python -m venv .venv
. .venv/bin/activate
python -m pip install -e .
python -m experiments.vitriol serve
```

Open **http://127.0.0.1:8765/** in a browser. Use `--port 8766` to change the port. Stop the server with Ctrl+C. The browser notebook belongs to this browser profile, hostname and port. Export copies before clearing local storage.

1. **Carbonate exchange** starts automatically. Click **Phases** to inspect species and signed amounts at a sampled time. Switch back to **Time series** and select concentration, amount or a pH observable. The pH conventions are separate. The dots are the recorded frames.
2. Click **Save**, then **Fork**. Keep the stock, schedule and vessel geometry fixed and change Davies to Ideal. Click **Run experiment**. The dashed curves show the baseline. Compare at the same stage and time. This isolates a modeling choice. Neither curve represents an observation in a physical lab.
3. Open **Conservation** for component residuals, limits, exchange and numerical adjustments. Check **Evidence** for the compiler bindings, sources and unrounded record. Choose **Export**, reload, then **Import** the exported JSON. The server recomputes it before display. A refusal or cancellation leaves the last completed result intact.
4. Try **Membrane switch** to inspect a change of boundaries. In **Closed calcite**, compare nominal and PHREEQC-effective constants on a converted molar basis. The one-litre cell must stay sealed and initially CO₂-free. These are finite-time dissolution models. Do not interpret the final frame as proof of equilibrium.
5. On [/field](http://127.0.0.1:8765/field), try **Run first stage** on a
tracer draft. [Save a checkpoint and resume](../../docs/research/vitriol/field-restart/README.md)
at a valve switch. Inspect a face in the completed field and compare
instantaneous flux (mol/s) to [reconstructed net transfers](../../docs/research/vitriol/transfers/ui.md)
(mol). The reconstruction uses the declared subflows. Simultaneous
monolithic reaction and transport are outside its scope. On equilibrated
liquids choose **Check pH bounds**. The [two checks](../../docs/research/vitriol/acidity/README.md)
separate local numerical error at the reported amounts from propagated
transport error. They do not measure physical error.

Open [/heat](http://127.0.0.1:8765/heat) to edit a standalone
[thermal diffusion scene](../../docs/research/vitriol/thermal/README.md).
Heat and chemical evolution are separate models.

In **Compiler**, select a molecule, then an arrow in the [marked proton relay](../../docs/research/vitriol/marked.md). With water in stock and a work limit of 12, compare the direct and two-step paths. Remove the water molecule or lower the work limit to 3. Both leave one displayed path, but only the latter truncates this search. Inspect the losses, atom maps, bond edits and reciprocal history. This formal example is separate from the physical systems. It supplies no kinetics, mechanism or handling advice.

### Carry a comparison to another browser

When dashed baseline curves are visible, use **Export comparison** to keep both completed records in a single file. **Import** checks both on the local server before replacing either view. Keep the file under one MiB. Use plain **Export** for a single record that the CLI can also replay. Neither download includes unrun edits or plot choices. **Replay** checks the current run in place and keeps the draft and baseline. A record hash identifies the content. Preserve a separate, trusted copy to detect replacement of both records and their hashes.

For an independent numerical check of the four documented liquid scenarios, follow the [decimal reference](../../docs/research/vitriol/lab/liquid-control.md). It uses the same chemical constants and recorded totals. It supplies no measured validation.

## Files, CLI and Python

The editor, CLI and Python use the same `vitriol/1` input and `vitriol-receipt/1` verification metadata. Browser import takes a full exported record. The CLI can also start from an editable specification.

```bash
python -m experiments.vitriol demo 1 > input.json
python -m experiments.vitriol run input.json > record.json
python -m experiments.vitriol replay record.json > repeated.json
cmp record.json repeated.json
python -m experiments.vitriol graph > formal.json
```

```python
from experiments.vitriol import core

spec = core.demos()[1]["spec"]
compiled = core.compile_spec(spec)
record = core.run(spec)
pin = record["verification"]["record_sha256"]
same = core.replay(core.decode(core.encode(record)), expected_sha256=pin)
print(same["result"]["frames"][-1]["concentrations_mol_L"])
```

Use `replay record.json --pin HASH` with an independently retained record digest to detect replacement by a different valid experiment. The hash covers canonical compact sorted JSON with the record digest field omitted. It provides content identity. It cannot establish authorship or empirical validity. Replay requires matching source bytes, versions and numerical output. Export the original source revision and environment with the file. For a changed solver or source, run the specification again as a new experiment. The versioned research format can change.

## What each run means

- The closed registry admits only the materials, phases and compartment assignments in the bundled examples. SMILES or formula resolution checks composition and charge against the kernel catalogue. The model supplies the species identity. A formula cannot identify an isomer. Inventory amounts are in mol, vessel volumes in L, schedules in seconds, temperature fixed at 298.15 K. The exchange world has two aqueous cells and a gas compartment. Adjust the paired ions together. Zero inventory is explicit. In the exchange world any positive input must exceed 2 × 10⁻¹⁴ mol. At or below this threshold the solver's absolute tolerance alone could mask half the inventory or more. Passing this input screen gives no accuracy guarantee. Unknown fields, arbitrary model code, external providers and unsupported boundaries are refused.
- The existing `sim_api_v2alpha` supplies the audited worlds, parameter tiers and conservation receipts. The record retains all macrostep samples, including both faces of a phase boundary. Aqueous concentrations use those raw amounts divided by the declared liquid volume. Small signed values can remain below zero within the solver floor. The record includes the minima and boundary adjustments. A resolution-limited negative inventory, uncertified execution or a refused phase prevents a modeled result.
- In the exchange world H, O and charge changes start from each stage’s first equilibrated frame. The legacy `reservoir_exchange` includes the external flux. Read **Implicit water** for the change at the start projection, then the H and O change after subtracting integrated external flux. These differences include numerical residuals. No independent water ledger exists, and charge balance uses an electroneutrality approximation. Closed calcite tracks water explicitly.
- The displayed state error estimate is the maximum absolute change in the raw endpoint amounts on doubling every stage's step count. It is neither a bound nor a measured error. The requested grid remains the displayed result. Neither parameter uncertainty nor experimental agreement is established. Reference comparisons in the underlying ladder concern earlier benchmarks. The independent measured gate remains open.
- A maximum of three stages, 64 requested steps in total and a second run at twice the resolution are permitted. The browser and CLI use a supervised worker with one numerical thread and a 60-second wall limit. On Linux the worker also limits CPU time to 50 seconds and virtual address space to 2 GiB. One workbench job runs at a time. Input and output are capped at one MiB each. A stopped job produces no record. An in-process Python call uses the caller's resources. Use the supervised interface for files from other people.
- The experiment source stamp includes the compiler tree, the workbench core, top-level sandbox modules and benchmark code and database files. The coupled positivity audit changed the source closure of the historical XXV calcite model. Retain its original registration and replay at the historical source revision. Do not replace old pins with current ones.

## Check the browser

With development dependencies, Playwright and Chromium installed, run the optional browser probe. It starts an ephemeral loopback server and checks the three demonstrations, reference comparison in the notebook, rejected tampering, cancellation, mobile layout, graph inspection and byte-preserving export.

```bash
python -m pip install -e '.[dev]' playwright
python -m playwright install chromium  # only needed without a local chromium executable
python -m pytest -q experiments/sandbox_foundation/tests/test_vitriol_*.py
python -m experiments.vitriol.e2e --out workbench-check
```

## Pause or move a series

Run `python -m experiments.vitriol.ensemble example` for an ordered plan.
The [restart guide](../../docs/research/vitriol/ensemble.md) shows how to
run one member, keep its checkpoint, move the directory and replay the
complete series. Each numbered file opens in the browser.
[Compatibility and migration](../../docs/research/vitriol/simulation-compatibility.md)
describe replay after a change of source. Restart notebooks after editing
the lab, kernel or compiler. A fresh, trusted import is required.

### Faster repeat clicks on Linux

For many Simple mode actions in one session, try the optional
[Linux runner](../../docs/research/vitriol/play_speed/loopback.md).
Start the server with `python -m experiments.vitriol serve --warm-play`.
It keeps one extra Python process in memory after the first Playground
action. Use ordinary `serve` on a memory-limited machine or for a
single lookup. Keep the source checkout and dependencies unchanged
while working. Restart after any update. Keep existing journals with
the original checkout.
