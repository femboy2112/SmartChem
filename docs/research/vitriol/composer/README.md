# Compose an experiment

The source checkout adds a shared editor above the [local workbench](../../../../experiments/vitriol/README.md) and [Spatial](../scene/README.md). Start `python -m experiments.vitriol serve` and choose **New world** or open [Create](http://127.0.0.1:8765/create).

The server supplies the registered families, material identities, compartment restrictions and models. A family selection loads its example into the draft. **Clear inventory** removes editable rows. It keeps mandatory fixed stocks, including water and initial ions in the sealed calcite model. Declaring a formula establishes only the identity resolution reported in the receipt.

## Try a new three-cell field

1. Choose **Equilibrated liquids**, then **Davies**. Open **Change dimensions**. Set three columns and one row, then **Create empty grid**. This clears walls, valves, reactive cells, stock, boundary rates and stages from the old layout.
2. Set the cell volume to 0.8 L, step size to 0.25 s and bulk exchange to 0.14 L/s.
3. **Add material** and declare 9 mmol acetic acid in cell 0. Add a second material and choose 3500 µmol dissolved sodium bicarbonate in cell 2. Changing a unit changes the meaning of the number. Cell 1 has no initial stock. Rows may appear in any order, with one entry per material and location.
4. Use four steps for the first stage. **Add stage** and enter three steps for the second. Select **Check inputs** to inspect schema, identity and admission. For a refusal example, assign the same material to the same cell twice. Fix the duplicate and check again.
5. **Run experiment** sends the checked declaration to the same worker. The solver may still refuse an admitted plan. The result preserves the declaration, exact unit projection, binary64 conversion differences and complete child record. The model uses unknown uncertainty and has no independent measurement verdict.
6. **Save** the world in the local notebook or **Export** the complete JSON. **Open in Spatial** verifies the world, transfers the original child record and replays it before display. Choose an observable, scrub the samples or fork the result to edit face topology. The native viewer exports the child record alone.

In **Carbonate exchange**, edit liquid and headspace volumes, material entries and gas and transport boundaries separately at each stage. For **Closed calcite**, try 8 mmol calcite, 120 s and six steps. These examples open in **Workbench** for inspection. **Switched tracer** can change rates, reactive cells and initially declared valve schedules. Enter physical grid lengths and diffusivities through the Python or CLI world declaration. The composer currently edits direct volume and exchange inputs.

## Precision and recovery

Every draft edit invalidates admission. Numeric fields reject underflow, excess precision and magnitudes that would change during JSON serialization. The world parser checks original file and notebook bytes before display. The server owns unit conversion and records its numerical loss. Use **Inputs & verification** to inspect the projection for each stock.

**Import result** takes a completed world record. It replays that record, preserving unsolved draft edits. This import path does not accept bare specifications or a standalone child. Export the world before navigating to a viewer to retain the wrapper, units and projection receipt. Navigation replaces the page, so an unsaved draft cannot be recovered that way. The notebook belongs to the browser profile, host and port. Child transfer uses one-use session storage. Unavailable storage can block transfer, while a file export stays available.

Command-line equivalents work in the same checkout.

```bash
python -m experiments.vitriol world-catalog
python -m experiments.vitriol world-example acetate > plan.json
python -m experiments.vitriol world-check plan.json
python -m experiments.vitriol world-run plan.json > result.json
python -m experiments.vitriol world-replay result.json > checked.json
python -m experiments.vitriol world-open result.json > child.json
```

To require a particular identity use `--pin` with an independently retained world record SHA-256 on replay or opening. Keep matching sources and numerical versions for replay. A successful numerical check cannot establish model fidelity to an unobserved physical system.

## Check pH in Spatial

For a completed ideal or Davies field choose **Check pH bounds** in the numerical checks panel. The [aqueous certificate](../acidity/README.md) covers both pH conventions at recorded samples. Conditional checks use the reported totals. Propagated checks also include the numerical error of transporting totals on this same grid. Each calculation can report an incomplete reference independently. A bound on a sampled numerical quantity gives no bound on physical behavior between samples, spatial resolution, model form or parameter uncertainty. **Export certificate** saves a separate response alongside the field record.
