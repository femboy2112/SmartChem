# Sucrose and water · model and controls before execution

Baseline `28db337c6dc2339c7ad98e84df6d8919b156ac42`. Expose a virtual
equilibrium puzzle with an exact inventory and a thermodynamic lookup.
Do not grant measured validation or make a timing, recovery or purity
prediction. This is a tabular model, not an empirical holdout.

The [NBS C440 scan](https://nvlpubs.nist.gov/nistpubs/Legacy/circ/nbscircular440.pdf#page=700)
at SHA-256 `7b4f9ef6138585e4ad12e516988458f17cbef0624651bec5e2227e6d8f76aca5`
gives Herzfeld's table on printed p. 676. Use Table 134, column 3,
grams of sucrose per 100 grams of pure water. The corresponding entries
in the Herzfeld column of Table 135 repeat this source. Table 135 shows
disagreement between authors and §XXII.1 on printed p. 359 explicitly
cautions that equilibrium is slow. The chosen rows define the model
values. The source and all rows were inspected before this exercise.

| °C | g of sucrose / 100 g of water |
|---:|---:|
| 10 | 190.5 |
| 20 | 203.9 |
| 30 | 219.5 |
| 40 | 238.1 |
| 50 | 260.4 |
| 60 | 287.3 |

Use only whole-gram stocks and additions. Never interpolate between
rows. An externally set temperature determines equilibrium instantly
within this model. Assume no evaporation, reaction, heat balance,
separation loss, retained liquid in the solid branch or delayed
crystallization. Each separation puts all water and dissolved sugar
in one branch and all dry sugar in the other. Both survive. Refuse a
second split until the two branches have been recombined. Active and
saved branch temperatures are independent. A recombination equilibrates
the sum at the chosen active temperature.

## Discriminators

* Compare all six saturation caps with an independently transcribed
  decimal calculation in grams. Include saturation and both sides.
* Start with 120 g sugar and 50 g water. Resolve the 20 → 50 → 10 °C
  path. Expect 18.05 → 0 → 24.75 g crystals. At 10 °C separate and
  advance both orders of fractions. Check every inventory prefix
  against initial masses plus explicit additions. Check swapped saved
  temperatures and noncommuting add, separate and recombine.
* Compare a deterministic set of valid paths against a separate
  two-compartment ledger and fractional equilibrium reference. Require
  exact equality at the milligram lattice and check rounded numeric
  fields as exact decimal strings. A numerical residual cannot be
  traded for acceptance.
* Reject unsupported materials or operations, duplicate JSON keys at
  ingress, noninteger stock or temperature, nonfinite data, detached
  pins, oversized inputs, stale sources, lost fractions and altered
  results even with a recomputed record digest. Use both 24 and
  25 operations. Replaying a different valid history must fail against
  the original externally saved pin.
