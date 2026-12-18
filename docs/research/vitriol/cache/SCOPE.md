# O · residual event expansion experiment

Freeze against #190 `f598aa2a00d73a617be53a7c6d0b7832510924ad` before fresh
workload measurement. Compare that baseline with an isolated candidate
export differing only in three files drawn from #184
`a3cdb09b9f83c7cf1529879c00e2a466428a2030`. The files are
`smartchem/experiment/event_cache.py`, `smartchem/experiment/event_search.py`
and `smartchem/verification.py`. No tracked core changes. Preserve the
baseline's 1.6.1 recognition, package version, search default and all
other evidence handling.

A preliminary unmodified #184 harness attempt
`python -m experiments.principia_event_cache --repeats 1` timed out on the
convergent control after 90 seconds under contention. [Failure](historical-timeout.txt).
Retest that original cell with the donor's own fixture and a longer wall limit,
separately from the new measurements. This preliminary attempt and the
published donor timings are prior evidence. No chosen threshold uses new
results.

## Frozen discriminators

* Direct baseline and explicit cache, plus unmodified candidate default and
  disabled controls. No process-global patching. Parse in each isolated
  worker. Use exact output membership, multiplicity, ordering, all fields
  including advisory fields, exhaustive flags, failed match counts, full
  work ledger and independently rerun reaction recognition. An independent
  literal encoding includes explicit types. A single mismatch disqualifies
  that path. Refuse work one canonical unit below positive measured demand.
* Workloads include an already-stocked water target, the existing ring
  lateral search, match budget one, symmetry-null benzene, inverse cycle,
  simple ester and held-out ester. Withhold literal reversed indices, changed
  terminal availability, capped counts and a second ester from tuning.
  Change stock, cap, match budget and atom order in a single warm process.
  Synthetic mutations must distinguish order, multiplicity, work and
  advisory changes. No chemical feasibility or process recommendation.
* Verify parity before timings. Record one cold call and nine warm calls
  per process per timed mode. One BLAS/OpenMP thread. Record separate wall,
  CPU, setup, peak RSS, cache counts, retained sizes, complete work and
  truncation data. Warm p95 uses nearest rank. A scoped gain requires both
  lower warm median CPU and lower warm median wall in that workload, with
  no output drift. Report all tail, cold and resource regressions. Estimate
  amortization from cold cost and warm savings only where observed.
  No general routing rule, installation change or release decision.

## Supplemental discriminator after first run

The first direct test incorrectly expected a cap of one to mark the one-route
ring result saturated. The actual receipt at the frozen baseline reports
complete because no second distinct route was encountered. Preserve that
case. Add the #184 scission fixture with two routes and the same call capped
at one, and require actual overflow, ordered-prefix identity, complete
evidence and canonical charge parity before and after restoring the cap.
Keep all seven timing rows as originally measured. This extra probe is
untimed and explicitly uses known donor literature in the repository.

## Untimed capacity extension

At the same baseline and candidate projection, compare the two paths on
the ring with match budgets 1 through 12 and then repeat budget 1. Expect
the 32-entry bound to engage and the repeated request to incur a miss
after eviction. After clearing, require zero retained entries and counters.
A separate synthetic material state with a 1,025-character label must bypass
retention. Check identical literal result and exact work in every case.
These probes exercise local capacity behavior and make no workload speed claim.
