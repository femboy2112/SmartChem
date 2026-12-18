# Project a verified input into an experiment

The [formal proof](../bridge/README.md) covers acetic acid, water,
acetate and hydronium. The transferable stock is the input acid. Water
becomes implicit solvent. The products and map stay in a separate proof.
Counterions, rates, amounts and time evolution cannot be deduced from the
arrow. Retain the handoff receipt and world result together.

From an editable installation of the checkout, create a request and
edit its stock dose, then verify it and open a draft for the separate
experiment admission check. Save the pin separately at creation.

```bash
python -m experiments.vitriol bridge-example > stock.json
python -m experiments.vitriol bridge-run stock.json > proof.json
pin=$(python -c 'import json; print(json.load(open("proof.json"))["verification"]["record_sha256"])')
python -m experiments.vitriol bridge-replay proof.json --pin "$pin" | cmp - proof.json
python -m experiments.vitriol bridge-open proof.json --pin "$pin" > draft.json
python -m experiments.vitriol world-check draft.json
python -m experiments.vitriol world-run draft.json > experiment.json
```

Replace the operation in stock.json with `infer_rates` and run
`bridge-run` again. The formal event remains available but the requested
law has status NO_MODEL. There is no draft for `bridge-open`. Replay
rejects a valid replacement if the caller supplies the original trusted pin.

The [acceptance checks](acceptance.md) include the separate browser overlay.
The CLI and Python slice depends on #204. The integrated preview also
includes the composer. Expand **From the compiler** under **Initial
inventory**, select a cell or vessel, enter the dose and select **Check
stock transfer**. Inspect the map and export the proof before applying.
After **Apply stock**, check the edited world before running. Draft edits
clear the proposed transfer.
