# Independent liquid projection check

## Fixed before comparison

At the 1.6.1-aligned workbench kernel `e3557f5`, exercise Carbonate
exchange and Membrane switch unchanged, then swap each activity model
and set the A and B volumes to 1.25 and 0.75 L respectively. Keep the
stock in mol and each original schedule, including both faces of the
closed-to-membrane switch. Include both cells at every returned time.
A missing or misplaced sample fails. Use 1e-11 s absolute clock tolerance.

Independently reconstruct each liquid's analytical concentrations from
the displayed amounts and declared volume, then solve the electroneutral
equilibrium with 40-digit decimal bisection. For Davies, reconstruct
ionic strength from all charged amounts, recompute gamma and check both
the species and the reported ionic strength. This tests consistency at
the sampled fixed point. It does not prove convergence or uniqueness of
the outer activity iteration. Ideal uses unit activity coefficients.
Check both pH definitions, all eight solutes and the amount-to-molarity
conversion. Do not import the operator's constants or numerical routines.
Use the same documented scientific inputs at 298.15 K.

The finite tolerances are 1e-8 in either pH, 1e-9 for the monovalent
coefficient, 1e-11 M plus 1e-9 relative for the root-derived concentrations
and ionic strength, and 1e-16 M absolute for conversion. These are software
consistency tolerances for the fixed cases only. The mixed absolute and
relative tolerance avoids demanding relative accuracy on numerical zeros.
Mutate one display pH, move 1e-5 M from HAc to acetate without changing
the summed acetate, substitute unit gamma for Davies, change one displayed
concentration and delete a transition frame. All five must be detected
without calling the receipt verifier or relying on a digest mismatch.

This reference conditions on the recorded totals. It cannot validate
transport, dissolution rates, the origin of those totals, the gas phase,
empirical accuracy or the closed calcite scenario. Its equations and
constants have the same source family as the production of the records.

## Finite results

The [frozen tests](../../../../experiments/sandbox_foundation/tests/test_vitriol_liquid_reference.py)
at `59bc9a6` first [failed to import](liquid-red.txt) the missing reference.
At `810262b4ea9de89e5c16eef804ff1e58b291cb89` the [Decimal implementation](../../../../experiments/vitriol/liquid_reference.py)
checked 156 sampled cell states. All five specified mutations were detected.
The [four observed cases](liquid-checks.json) gave a largest absolute
activity pH difference below 5.4e-15, concentration pH difference below
6.6e-15 and concentration difference below 1.4e-17 M. These are arithmetic
discrepancies under common assumptions. They do not estimate predictive
precision. The [workbench tests](liquid-tests.txt) passed 61 cases without skips.

Use CPython 3.12 and the source environment in the lab guide. Record pins
depend on the complete kernel revision, numerical platform and package version.
The demo description follows the B-to-gas transfer in
`experiments/sandbox_foundation/unified_chemical_world.py:237–241`.

```bash
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
PYTHONPATH=. python docs/research/vitriol/lab/check_liquids.py
python -m pytest -q -rs --tb=short experiments/sandbox_foundation/tests/test_vitriol*.py
```
