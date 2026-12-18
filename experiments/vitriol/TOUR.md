# A first experiment in SmartChem

Run the [local workbench](README.md#first-run) from a source checkout.
For a shorter introduction, [try the two-glass experiment](../../docs/research/vitriol/playground/README.md)
in **Simple mode**. This full-lab tour uses real Chromium captures from a fresh installation of
[8a78a6f](https://github.com/femboy2112/SmartChem/tree/8a78a6f17ca88c3fc910fd90f050d5804c9c2424).
All examples below are computations. A successful replay establishes
reproducibility with the same code and inputs.

## What happens when two liquids start apart?

Open [Create](http://127.0.0.1:8765/create), choose **Equilibrated liquids**
and **Davies**. Under **Change dimensions** choose three columns, one row
and **Create empty grid**. Follow the [stock and schedule example](../../docs/research/vitriol/composer/README.md).
Leave the middle cell empty of solute. Before running, predict whether
mixing the two ends will change pH in the middle.

![Three-cell world with two declared stocks and two stages](../../docs/research/vitriol/checks/ii/install/8a78a6f/world.png)

**Check inputs** and **Run experiment**. Save the result and export the
world. Open it in Spatial. Compare the end cells and middle cell at the
first and last samples. Try **Check pH bounds**. One result checks the
local calculation at the reported amounts. The other also accounts
for the uncertainty in numerical transport. A missing enclosure leaves
the corresponding accuracy question open.

For a molecular alternative, expand **From the compiler** in the
initial inventory. Supply an amount and location for the checked neutral
acetic acid input. Export the atom map before applying the edit. Try
the rate question. NO_MODEL means a balanced formal accounting step
supplies insufficient evidence for a kinetic law. The
[handoff and run](../../docs/research/vitriol/bridge-ui/README.md) have separate receipts.

## Which way did the material move?

Open [Spatial](http://127.0.0.1:8765/field) for a **different**, illustrative
tracer model. Follow the [valve switch](../../docs/research/vitriol/scene/README.md#explore-a-valve-switch).
Compare both sides of a switch. A valve may change the flux at the same
time that the stock is continuous. **Run first stage** on a switched
draft to try [checkpoint recovery](../../docs/research/vitriol/field-restart/README.md).

![Tracer field with an editable mesh and selected sample](../../docs/research/vitriol/checks/ii/install/8a78a6f/tracer.png)

Select **Reconstruct transfers** on a completed tracer run. Here the
0 → 1 row shows negative net A. More A moved toward cell 0 than toward
cell 1 during that transport step. The 3 → 4 wall is closed and both
amounts are zero. These integrals in mol are reconstructed from the
model. Instantaneous flux in mol/s is a different quantity.

![Signed amounts across a valve and a wall](../../docs/research/vitriol/checks/ii/install/8a78a6f/transfers-1390.png)

## How much does the model choice matter?

Open the [Workbench](http://127.0.0.1:8765/). Save the carbonate exchange
run, fork it and change only Davies to Ideal. Compare the same pH
definition at matching times. **Export comparison** and import it in
a new session to recompute both traces. Preserve original record pins
outside the notebook to detect replacement.

![The same experiment under two activity assumptions](../../docs/research/vitriol/checks/ii/install/8a78a6f/comparison.png)

For an independent visual control try [Heat](http://127.0.0.1:8765/heat).
It models thermal diffusion separately. There is no thermal feedback on
the chemical examples. See the [evidence record](../../docs/research/vitriol/checks/ii/CONTINUATION.md)
for exact versions, runs and limitations.
