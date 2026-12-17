# Uniform geometry bridge controls

Freeze before building the adapter on field `eb80131e7dc5fa4b9ada36463058909a8743693d`
with `experiments/vitriol/instrument.py` from `385931b`. Scope is the
dimensionally consistent projection of declared synthetic diffusivities
through an existing field law. No measured diffusion, thermal or continuum
accuracy claim.

* For each square cell edge h and thickness b in metres, the wetted
  vertical face area is h b m² and the center distance is h m. The volume
  is 1000 h² b L and k = 1000 D (h b)/h L/s. Perform the decimal-rational
  derivation once per shared metric. Preserve the signed difference from
  the binary64 kernel values. Require positive finite input, exact and
  projected bounds, no supplied derived quantities, no new schemes.
  Compare non-cubic fixtures to direct area/distance calculation and XXV
  at relative tolerance 2e-15. Refuse D = 0.006666666666666667 m²/s with
  b = 0.15 m even though its k rounds to 1 L/s.
* For a closed two-cell strip, 0.02 mol A initially in cell 0, no other
  stocks, reactions or boundaries, monolithic eight steps of 0.125 s,
  require all samples within 2e-9 mol of the analytic difference mode
  exp(−2Dt/h²). Use h = 0.1 m, b = 0.04 m and D = 0.001 m²/s. Doubling
  thickness alone must preserve the amounts, doubling h alone divide
  the decay rate by four, doubling D alone double the rate.
* For a 0.4 m sealed strip of n = 2, 4, 8 cells, h = 0.4/n, b = 0.04 m,
  D = 0.0032 m²/s, no other processes, t = 1 s, use initial A concentrations
  0.02 + 0.01 cos(πx/0.4) mol/L sampled at centers. Expect the discrete
  mode with rate 4D sin²(π/(2n))/h² to agree within 2e-9 mol and continuum
  RMS concentration error ratios 3–4.5 versus the Neumann mode with
  decay rate D(π/0.4)². Only this smooth strip control has a convergence
  expectation. Its transverse width varies with resolution.
* Verify byte-identical child records against independent dispatcher calls
  for tracer and admitted aqueous fields. Distinct geometries with equal
  V and k must share the child behavior but have different parent pins.
  Refuse unequal bulk diffusivities for the liquid adapter, superseded
  source and external pins and freshly self-hashed geometry, result or
  nested receipt alterations. Refuse unsupported heat, phases, malformed
  topology, nonfinite or out-of-domain inputs before solving.
