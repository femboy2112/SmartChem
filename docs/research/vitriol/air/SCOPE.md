# V3 finite check · equilibrium oxygen in air-saturated pure water

**Model-only test design.** This is neither a measurement registration nor a
permission to evaluate any study. Do not use published observations, means,
uncertainties, plots of residuals, or candidate conditions in this check.
Source screening elsewhere exposed historical results to a reviewer.
No comparison to the screened measurements is part of this experiment.

Use the Benson and Krause freshwater formulation as adopted by the USGS,
[Technical Memorandum 2011.03](https://water.usgs.gov/admin/memo/QW/qw11.03.pdf)
SHA-256 `3e1c50979cbaadbf88bf832e7a3e14e30b883a438f0e6f50082fec01254eec12`,
attachment A2 equation 1 and A4 equations 7–11. Use exactly zero salinity,
liquid freshwater at equilibrium with ordinary air saturated with water vapor.
Pressure is total barometric pressure in atmospheres. Output is dissolved O₂ in
mg/L. Admit the full stated 0–40 °C and 0.5–1.1 atm domain. Refuse any box that
extends outside it, even when the midpoint is inside. Require unambiguous unit
and medium labels. Propagate only the declared input intervals and numerical
roundoff, without a statistical or physical coverage claim.

## Fixed synthetic discrimination

- Exact decimal inputs. All 30 pairs in the Cartesian product of temperatures
  0, 1.15, 11.7, 23.25, 39.9 and 40 °C and pressures 0.5, 0.764, 1, 1.062
  and 1.1 atm. Independent high-precision direct evaluation of the same published
  equations must lie inside every point enclosure. Maximum enclosure width
  1e-30 mg/L. A wide vacuous interval fails.
- Independently check signs of pressure and temperature derivatives on the
  declared rectangle. Every grid point must lie in its parent box. Re-evaluate
  under changed ambient decimal precision and rounding modes.
- Positive controls include atmospheric pressure where the pressure factor is
  identically one. Negative controls include an extra oxygen-fraction factor,
  omitted vapor-pressure correction off atmosphere, Kelvin supplied as Celsius,
  hPa supplied as atm, an out-of-range endpoint, reversed endpoints, unsupported
  gas or salinity, float coercion, forged input bounds, provenance, output or
  empirical status. A control that does not discriminate reopens the check.
- Preserve full input, source, numerical, environment and verification results.
  These choices are frozen before the numerical comparison. A later study
  requires separate signed-off admissibility, independence, uncertainty,
  threshold and control rules fixed before its comparison. No measured
  validation follows from this exercise.
