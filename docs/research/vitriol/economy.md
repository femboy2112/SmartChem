# V4 finite inventory searches and observation

This source-only experiment extends [Principia #184](https://github.com/femboy2112/SmartChem/pull/184)
at `a3cdb09b9f83c7cf1529879c00e2a466428a2030` on main baseline
`b4209dd4e2e71fa907e9037be2da56263d3ff11c`. The marked carrier, source relation and inventory
composition enter through `1afb51fe01d2d0236ddce87a1f4c21a282e634fb`.
Commit `61ac5b7daa6490753b0cdf2d8eef4bda81110bdf` moves the [counted quotient,
witness DAG and minimax observer](https://github.com/femboy2112/SmartChem/blob/a3cdb09b9f83c7cf1529879c00e2a466428a2030/docs/research/principia_chemicae/OBSERVATION.md)
and ordinal event checks under `experiments.principia`. Module-qualified research digests change.
The released 1.x package, search, work counters, OutputContract and wire are untouched.

## What each step establishes

* `inventory_machine` compiles whole stocks, event kinds, provenance and projection into a
  finite observable task. `minimize` preserves per-request order in ordered mode, including
  duplicate rows. `verify_quotient` checks block stability directly on the supplied machine.
  The caller must build that machine from its own pinned inputs. A claimed source label
  cannot authenticate externally supplied transitions.
* `pack_lifts` shares literal suffixes and retains ordered roots. Unpacking checks both
  source and capsule against caller-held digests and replays every witness. Two different
  marks can pass the same history request. The archive pin distinguishes that substitution.
* `Observer` computes exact minimax probe choice only for the declared, jointly accessible
  readings on one fixed snapshot. Missing predictions allow all declared outcomes.
  Readings need a separate trusted digest. The caller supplies source authority.
  Ambiguity output and optimization have separate budgets. Probe costs are computational.
* `certify_event_route_rank` checks lexicographic decreases along displayed typed steps.
  It confers neither completeness nor feasibility.

## Frozen prefix experiment

For an ordered machine, exact start key, ordered request tuple and final observation, emit
each matching path in preorder with its per-request positions and literal rows. Charge one
unit per visited node including the root and null leaves. Preserve each row's separate cost.
A work cut before another node is WORK_LIMIT. Hitting the result cap is always RESULT_LIMIT,
even at the last leaf. Only natural exhaustion is EXHAUSTED. PAUSED and CANCELLED yield a
cursor. Persist each page separately and retain its cursor digest in trusted storage. The
cursor commits progress and task, while integrity of the caller's accumulated pages needs
their own pins. Resuming emits only new paths. A digest carried alongside untrusted data
alone grants no authority.

Each suffix at depth d is a leaf when d equals the request length. Otherwise visits equal
one plus the sum of child visits and matches equal the sum of child matches, including
duplicates. Suffixes at equal depth in a verified block have equal summaries by backward
induction. A subtree with no matches can therefore be skipped by charging exactly the part
of its preorder interval before the stop. Already visited intervals can likewise be skipped.
Traversal emits from literal states even when the counts share a representative.

The run binds the entire machine and task, including both caps. Hidden history-dependent
rules must first be made explicit in the machine state. No inference about arbitrary
recursive route caching follows. There is no cross-run global cache. Use
`Search(machine, task, indexed=False)` as the direct path. Maximum horizon is 64, result
cap at most 4096, work cap at most ten million. Preparation charges states plus transitions
and each memo entry plus its selected rows. Overruns raise `RefinementBudgetExceeded`.
These structural limits assume trusted in-process labels and records. They do not bound
arbitrary input bytes, replace process limits or make an untrusted plugin safe.
Cancellation is cooperative between actual subtrees. Preparation is synchronous.

### Acceptance fixed before benchmark

Require exact equality to the independently expanded preorder for all work caps 0–14 and
result limits 1–4 on a convergent fixture and its permutation, then check 50 seeded cyclic
cases, actual inventory events, empty futures, duplicate witnesses, source mutations and
every declared split in `tests/test_vitriol_index.py`. In four fixed synthetic workloads
require identical direct and indexed page digests, statuses, work and emitted counts on
each run. Require cancellation at a half-work checkpoint to preserve progress and resumed
concatenation to reproduce the full output. Timing never excuses a mismatch.

Run `python -m experiments.principia_benchmark` on Linux. Each case and mode uses a fresh
process. Collect nine fresh-plan construction plus execution samples (cold), then nine
executions on one retained plan (warm). Imports and fixture creation are excluded. Report
nanoseconds, median, nearest-rank p95 (the largest of nine), process high-water RSS in KiB,
retained spans, one cancellation and one resume time. Timings on a shared CPU are descriptive.
