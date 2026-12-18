# XXIII activity scales and solubility units

Challenge c966e56b5089f4a9814004dfc2d1c6ec055ba128. A separate
PHREEQC deck reports ACT("H+") on the molal standard. Under the
[declared convention](../../../../../experiments/sandbox_foundation/standard_state.py),
a molar kernel with a_c = 0.997047 a_m describes that same activity at
25 °C. Require a residual below 1e-8 independent of the final solvent
mass per litre. Require the signed error from copying the raw molal pH
to agree to 1e-13 with log10(0.997047). Preserve the frozen result,
input databases, solver and all Ca thresholds.

The nahcolite stress test must still refuse. Preserve the existing root
and 1.65–1.75 range on the unguarded one-litre counterfactual only.
A molar proxy divided by a molality has dimensions of kg/L. No
dimensionless discrepancy or uncertainty interval is available for
that pair. Neither comparison is an independent measurement.
