# Preregistered field controls for VITRIOL II

Base `0e2a1635f341e573b4dbaa9bacab1119d1bfe3b0`. Scope P1, S1 and parts
of S2–S5. The candidate is a data-only finite rectangular network of
well-mixed cells executing XXV's existing `run_reactive_grid`. Aqueous A and
B, immobile S, one formal neutral unit X each. A and B exchange only within
their own phase. Reversible A ⇌ B conversion in selected cells, S → A release
in each cell, inlet and drain of A, fixed temperature, diffusion, walls and
scheduled valves. Parameters are synthetic. No measurement, thermal,
granular-motion, continuum-error, uncertainty or release qualification.

## Criteria fixed before implementing or running the field

* Closed JSON vocabulary and explicit bounds. Refuse booleans masquerading as
  numbers, out-of-band rates/stocks, nonfinite values, unknown code, heat,
  wrong units, overbudget graphs and schedules, nonadjacent or reversed
  faces, duplicate or undeclared valves and events. Exercise the full
  36-cell, 24-step, four-stage record under 1 MiB. Require source agreement,
  complete canonical replay and rejection of forged results, source,
  identity, time, valve, flux and grain fields even with a new self-hash.
* Per macro step compare all inventories to a numerical reference using the
  independently assembled XXV affine generator and matrix exponential,
  carrying the reference state across stages. Include both sides of events.
  Preserve the maximum absolute discrepancy as an estimate. Require agreement
  within 2e-9 mol for the monolithic fixtures below, including a distinct
  2D oracle assembled directly from the wire by neighbor differences and
  integrated with DOP853. A topology/valve mutant must change the result
  by more than 1e-7 mol. Require closure of per-stage, per-cell and
  per-species reference signed integrals within 1e-11 mol for the fixtures.
  Log them separately from instantaneous rates and the kernel's independently
  integrated external ledger. Grain counts plus exact remainders must
  reconstruct the binary64 solid stock at every observation.
* Probe analytic one-cell source/drain, reversible conversion and solid
  decay, a sealed two-cell eigenmode, wall-isolated and empty cells,
  zero conductances and rates, minimum inventory 1e-8 mol, mirror
  symmetry and a uniform equilibrium. Use 2e-9 mol absolute for ordinary
  states and 1e-12 mol for the minimum inventory control. Check valve
  switch continuity bitwise and compare signed flux before and after.
* For n = 2, 4, 8 sealed strip cells, use dx = 1/n, V = dx L, k = 0.02/dx
  L/s, no reaction, t = 1 s. Start A at cell-center samples of
  0.05 + 0.02 cos(πx) mol/L. Compare to the exact discrete eigenmode with
  decay rate 4 × 0.02 × n² sin²(π/(2n)) per second and to the continuum
  cosine with decay rate 0.02 π². Require discrete agreement ≤ 2e-9 mol and
  successive continuum RMS concentration error ratios between 3 and 4.5.
* Temporal discriminator at 1 s on two cells of 1 L each, unequal
  conductances (0.3, 0.03) L/s, reaction in cell 1 only (0.9 forward,
  0.2 reverse per second), 0.01 mol A in cell 0 only, no other reactions
  or boundaries. Require a nonzero commutator and successive endpoint
  max-norm error ratios between 1.7 and 2.5 (Lie) and 3.3 and 4.8 (Strang)
  against the affine reference for 4, 8 and 16 steps. Require monolithic
  agreement within 2e-9 mol. Control zero reaction and zero commutator.

Fixture tolerances discriminate implementation failures only. Never infer
state accuracy from mass closure. Retain failed controls, observed timings,
peak memory and exact revisions. A numerical discrepancy or a refusal
does not permit post hoc adjustment of a threshold to pass the original
test.

## Additional cycle discriminator after the initial numerical controls

Freeze relative to `a8dbf2666492dda626db02a38aa72af23f680071` before
running this new scene. For the present homogeneous species conductance
and common cell volume, signed integrated reference transfers on the
open subgraph are gradients of integrated stock times k/V. Their sum
on each oriented cycle vanishes in exact arithmetic. A node ledger
alone cannot check this.

Isolate cell 4 in a 3×3 world by four walls. Place a valve between
cells 3 and 6. Start with 0.01 mol of A in cell 0 and no other material.
Set k(A) = k(B) = 0.25 L/s, V = 1 L, no reactions, inlet or drain, and
run monolithic with two 0.25 s steps open and two such steps closed.
Independently expect the eight perimeter edges then a cut perimeter,
with one and zero independent cycles respectively. Test incidence and
cycle sums in exact rational arithmetic over the serialized binary64
fluxes. Require per-species net closure and absolute cycle defect ≤ 1e-12
mol on this fixture. Require zero through closed faces. A fresh mutant
adds a directed circulation of 2⁻²⁰ mol B to each ring edge when open.
This must leave every cell balance exactly unchanged yet trigger a cycle
defect of 8 × 2⁻²⁰ mol. A true discrepancy remains an observed failure.
This is an offline check on the separately identified affine reference.
