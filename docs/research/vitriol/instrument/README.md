# A liquid room with a valve

Use the [workbench](../../../../experiments/vitriol/README.md) or reproduce from the checkout.

```bash
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
python -m experiments.vitriol field-aqueous > scene.json
python -m experiments.vitriol field-run scene.json > experiment.json
python -m experiments.vitriol field-replay experiment.json > replay.json
cmp experiment.json replay.json
```

Use a separately kept record SHA-256 with `--pin` to bind a particular experiment.
Replay verifies local consistency under a trusted installation. A file alone
cannot establish who produced it. Experimental receipts can change when
scientific sources or library versions change. Keep the checkout and environment.

## Chemical scope and reduction

Choose `acetate-ideal` or `acetate-davies`. Each cell holds liquid at
298.15 K. A is the total of acetic acid and acetate. B is total inorganic
carbon with equimolar sodium. Initial analytical concentrations are
bounded by 0.025 mol/L each. Independent mixing of ions, solids, kinetic
terms, exterior exchange and temperature programs are outside this model.
The two conserved totals are **components**, not literal free molecules.

For a species column c, the bulk flux on a face is k(cᵢ − cⱼ). For any
constant linear balance row b, applying b to this flux gives exactly
k(bcᵢ − bcⱼ). The same k for every dissolved species is essential. This
also preserves electroneutrality and the sodium–carbon equality in the
ideal mathematical dynamics. Local acid/base equilibration leaves those
component totals fixed. Thus in the instantaneous-equilibrium limit the
component evolution is autonomous. Advancing amounts and solving local
equilibrium at each requested time suffices. Averaging pH would be wrong.
No kinetic rate, gas escape or closed-solvent claim follows from this reduction.

`instrument._aqueous` uses the [field](../field/README.md) with zero reaction
and solid terms. Analytical changes and aqueous charge residuals are
reported separately. X in the stage ledger is just the redundant A+B sum.
The per-cell solve is `MixedAcetateCarbonateEquilibriumOperator` in
`experiments/sandbox_foundation/general_equilibrium.py`. Solver verdict,
nonnegativity, charge and component sums must pass. Repeated cells use
a per-request cache keyed by the exact pair of transported amounts with
fixed volume and model. At most 36 cells × 28 observations. The field's
matrix-exponential difference concerns only the transported inventories.
No pH enclosure or uncertainty interval is inferred. See [the independent
decimal root and switched valve checks](ACCEPTANCE.md) and [initial
failure](red.txt). A second failure exposed [incorrect inherited labels](labels-red.txt).

## Direct checks

```bash
python -m pytest -q experiments/sandbox_foundation/tests/test_vii_instrument.py
python -m experiments.vitriol.provider_e2e
python -m experiments.vitriol.field_e2e
```

The browser checks require the optional Playwright package and Chromium.
The browser receives results from one supervised local worker at a time.
No physical equipment interface is present. The [second formal provider](../provider/README.md)
can transfer labelled water on paper. Such a correspondence supplies
neither kinetic nor thermodynamic data to the liquid experiment.
