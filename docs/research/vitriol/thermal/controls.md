# Standalone thermal control

Freeze before implementation and evaluation against baseline
`2e6a4f4d123bde5688c895db3a6e7b1c5fdfb4cd`. This lane is optional
synthetic conduction only. No chemical model consumes its results.
Reuse the sandbox `twocell` model's constant C, U = CT in J, pairwise
power G(T_hot − T_cold) in W and fixed-temperature reservoir law.
Extend the graph to bounded rectangular XXV neighbors with insulating
walls and staged valves. Temperature inputs stay in [278.15, 318.15] K,
uniform C in [1, 100] J/K and G in [0.01, 1] W/K. No heaters,
reaction energies, temperature-dependent coefficients or equipment.

## Discriminators

* Require samples of the augmented affine exponential and symmetric
  spectral propagation to agree within 1e-10 K. Both share the same
  discrete operator. Require the per-stage temperature maximum principle
  within 1e-10 K, cell step energy closure within 1e-9 J and aggregate
  closure within 1e-8 J. No silent clipping. Compare signed integrated
  transfers from temperature integrals against energy changes independently.
* Compare to closed analytic two-node relaxation for C = 2 J/K, G = 0.5
  W/K, initial 308.15 and 288.15 K, step 0.25 s to 1 s. Check every
  temperature, direction, instantaneous power and integrated energy.
  Reverse the gradient. Insulate or close the face. Require the same
  equilibrium in a uniform grid. Use absolute 1e-10 K, 1e-10 W, 1e-9 J.
* One cell, 4 J/K, initial 288.15 K coupled to 308.15 K and 278.15 K
  reservoirs at 0.6 and 0.4 W/K. Compare analytic reservoir energies
  individually. Opposite equal couplings of 1 W/K to 308.15 and 288.15 K
  at 298.15 K must produce opposite nonzero heat transfers despite zero
  net heat. Same tolerances.
* Non-square 3×2 example, a fixed wall, a switched valve and changed
  boundary contacts. Independently assemble by direct neighbor differences
  in absolute kelvin. Integrate samples and faces with DOP853. Require
  ≤ 1e-9 K, ≤ 1e-8 J, stage event continuity and zero time-integrated
  transfer on START frames. The permanently shut valve mutant must differ
  by more than 1e-4 K. Check the full grid/step budget within 1 MiB.
* Reject malformed topology, interior or duplicate reservoirs, unknown
  units, code, chemistry, booleans, unsupported temperatures and thermal
  resources. Require full canonical replay and refusal on silent mutation
  of heat or sign, units, topology or source even with a new self-hash.
  Perturb the state propagator and its integral channel independently
  to exercise distinct numerical gates.

Report observed failures without adjusting the thresholds. These
controls make no continuum, measured, coupling or release claim.
