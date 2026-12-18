# Closed calcite comparison audit

The live baseline for #165 and #197 is
`3237f1385b0332edc49c0af63d7bc5fa91af383f`. An exploratory phreeqpython 1.6.2
check on #188 (`7a4067663c30484de78cec9d79084a14e167d770`) varied the
initial water from 1 to 2 to 4 kg. `Solution.total("Ca", "mol")` scaled
with water. Its ratio to the sum of the four Ca-bearing species molalities
equaled the final solvent mass. At 1 kg initial water this mass was below
one by about 1.5 parts per million. The historical field called
`Ca_total_molal` stores amount. This audit uses a known discrepancy and
a known comparison. No new measured data or empirical holdout is involved.

## Checks fixed before the repair

* Preserve the XXIII-S4 JSON, the historical amount pin
  1.2300690436987488e-4 mol (relative tolerance 1e-9), database pins,
  source files of the archived reproduction, chemistry and rate constants.
  A live rerun must use a separate output path.
* Repeat the saturated calcite comparison at 25 °C. Require the independently
  reported sum of Ca-species molalities to agree with the live total molality
  at relative tolerance 1e-10. Cross-check against a separate PHREEQC input
  deck using SELECTED_OUTPUT for Ca, TOT("water") and SOLN_VOL, at relative
  tolerance 1e-8. Check both 1 and 2 kg initial water. Amount is extensive,
  while molality and molarity should be unchanged within 1e-8 relative.
  Require absolute calcite saturation index below 1e-9.
* Distinguish dissolved amount divided by water mass, amount divided by
  solution volume and the XXIV dilute standard-state comparison against
  molality times 0.997047 kg/L. Solution density includes solute mass.
  Reject using amount directly for molality or density for kg water per L.
* Retain the published XXV live gates unchanged for the corrected dilute
  comparison. The transported target is −7.1e-5 ± 1e-5, the legacy target
  is 2.98e-3 ± 1e-4. Keep the two original 1 L kernel inputs, 6000 s,
  60 steps, tolerances 1e-10 and 1e-18. Record the separate actual-volume
  residuals descriptively. No parameter fitting.
* Compare kernel model and reference only. Keep measured validation false.
  No claim of independent source families or of precision beyond the
  declared numerical checks.
