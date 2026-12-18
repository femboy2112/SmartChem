# Closed bulk mixing and instantaneous aqueous projection

Baseline 0e2a163 lacks a topology editor and a liquid projection over XY cells.
Require a closed two-cell exchange with equal volume V, conductance k and
time u since valve opening. On each component the mean is constant and
the difference follows exp(−2ku/V). At every returned sample on both
sides of a switch require absolute error below 1e-11 mol for this fixture.
For both declared activity laws use an independent 40-digit charge root
at the transported totals. Recompute the Davies coefficient from returned
ionic concentrations. Require pH agreement within 1e-8, species and ionic
strength within 1e-11 M + 1e-9 relative, and charge within 1e-10 M.
Challenge unequal conductances, model smuggling, selective exchange,
nonzero kinetics, solids, concentration overflow, wrong pins, substituted
results with refreshed digests and cross-route submission. Check canonical
Python, CLI and loopback receipts. Preserve legacy dispatch. This experiment
has no measurement lane. No pH bound follows from a transport estimate.
