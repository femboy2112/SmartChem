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

### Observations on `97461bd53a22c209b5a6754fc66c734eef20e66f`

The [raw benchmark](economy-benchmark.json) shows exact direct/indexed output parity in
these cases, including cancellation and checkpoint recovery. The following medians
are rounded to microseconds. RSS is peak process KiB, shared by both modes in each row.

| Synthetic workload | Logical visits | Paths | Fresh direct / indexed µs | Warm direct / indexed µs | RSS KiB | Spans |
|---|---:|---:|---:|---:|---:|---:|
| Sparse goal | 88,573 | 1 | 166,937 / 268 | 96,034 / 28 | 13,696 | 21 |
| No matches | 88,573 | 0 | 93,953 / 254 | 95,391 / 3 | 13,696 | 21 |
| Duplicate outcomes | 364 | 243 | 656 / 631 | 286 / 362 | 17,652 | 6 |
| Four visits | 4 | 0 | 199 / 249 | 6 / 4 | 13,696 | 21 |

Here the index can skip large null subtrees. It lost time on warm duplicate output and
four-visit cold searches. RSS at this granularity cannot establish a memory saving.
The [actual observer probe](economy-observer.json) reproduced eight expanded positions
in five stored nodes, a configuration probe cost of two, and two unresolved pairs with
an unmarked rival. These are observations about finite declarations.

```bash
PY=/workspace/venv/bin/python scripts/run_suite.sh tests/test_principia_{carrier,history,history_interface,history_capsule,event_rank,observation}.py tests/test_vitriol_index.py
python -m experiments.principia_observer
python -m experiments.principia_benchmark
```

[Focused runner output](economy-tests.txt) records 60 passes with no skips. During
development, cancelling a resumed all-null interval incorrectly exhausted that interval.
The dedicated test now checks cancellation before charging the remaining interval.

## Marked proton-transfer compiler

`experiments.principia.marked_index.search` is an opt-in acceleration of the V1 marked
compiler's actual breadth-first search. It returns the original `SearchResult`.
In this model only the joint inventory affects enabled events. For a fixed provider,
registry order, target and starting stock, each suffix depends on the entire current
stock, distance to this BFS layer and remaining attempt budget. Count attempts only
on the last edges of that layer, including failures. Earlier layers have already run.
Concatenating each literal event prefix with its ordered child words reproduces the
BFS layer by induction. At most arity raised to the remaining distance attempts exist
under any one row, allowing budgets above that bound to share a key. A truncated child
stops the parent immediately. The 1,024-entry transition and suffix caches are local
to one call and cleared before returning. This is valid only while the provider is
closed, stock determines transitions, and no additional visit rule depends on history.

Acceptance requires exact dataclass equality with `vitriol_marked.search` and passage of
`vitriol_marked.verify_search`, including every prefix on small stocks and the depth-eight
convergent control at cuts 0, 14, 1092, 3278, 6721, 9839 and 9840. Six net direct transfers
can result from six direct steps, one relay and five direct steps in 42 orders, or two
relays and four direct steps in 420 orders with sufficient stock. Expect 463 witnesses.
Before timing, fix two cases at 2 and 9840 attempts. Require exact digests, no drift and
independent verifier success. Measure the first call and nine further calls in a separate
Linux process per case and mode, including registry construction each time. Sample RSS
before running the checker. Reproduce with `python -m experiments.principia_marked_benchmark`.

[Native run](economy-marked-benchmark.json) at
`ae0e9b8706f964cbcdea59e4a099b0008fac4c15` on the same shared Linux worker
found identical result digests and successful independent replay in each pair.
At 9,840 attempts, both exhausted the depth-eight space with 463 ordered witnesses.
Repeated-call median was 731.3 ms direct and 21.6 ms indexed. First calls were
756.7 and 46.4 ms, peak RSS 21,624 and 17,400 KiB. At two attempts both correctly
reported INCOMPLETE with zero witnesses. CPU contention and separate processes limit
timing comparisons, especially for these tiny prefixes. Direct execution remains
the default. Next test a broader, separately audited provider under the same caps
before generalizing reuse.

The [combined V1/V4 focused run](economy-marked-tests.txt) at the same pin passed
74 tests with zero skips, including the earlier 60. Ruff passed on all V4 Python files.

```bash
PY=/workspace/venv/bin/python scripts/run_suite.sh tests/test_principia_{carrier,history,history_interface,history_capsule,event_rank,observation}.py tests/test_vitriol_{marked,marked_index,index}.py
```

## Challenge to fixed-snapshot observation and quotient order

At `b786a0a4573056947da2b590b7694fd28ab762b3` the observer accepted a one-shot iterator where
the API required a tuple. Filtering consumed the evidence. The ambiguity witness then
reported both outcomes `a` and `b` for a probe already pinned to `a`. The new control
`test_one_shot_evidence_cannot_reintroduce_excluded_outcomes` failed before repair.
Commit `5517cfd2b007c7027ebd541b88a3010e972a41d1` now requires an immutable tuple of
reading and digest pairs at intake. The positive control retains just `a`.
The three affected test files passed 36 tests with zero failures, errors or skips
on Python 3.12.14. These overlap the preceding regression run.

The [independent finite checker](../../../experiments/vitriol_observation_reference.py)
at `d99bcba7dc0c5dfb822a40e944099297384cf7bb` expands every complete admissible
reading vector for each sampled snapshot. A reading partitions these vectors by one
coordinate. Minimizing over unused probes and maximizing over nonempty groups gives
a separate reference for worst-case cost. A probe with just one possible reading
can be skipped because it has positive cost. Every vector is consistent with a
single rival, as required by the declared joint access model. Shared hidden
constraints would require a different model.

For the quotient, expand per-request trees with ordered rows or counted, sorted
rows as specified by each machine. Comparing trees through depth `n-1` suffices
on `n` states because every strict refinement increases the block count and an
unchanged partition stays fixed. The [receipt](economy-reference.json) records
zero discrepancies in cost and ambiguity existence across 1,750 synthetic
snapshots and in partition membership and first separating depth across 10,080
state pairs in 1,260 machines. The first exploratory run informed this
regression corpus. This check uses the same declarations and separately derived
algorithms. It makes no empirical measurement claim.

```bash
PY="$(command -v python)" OPENBLAS_NUM_THREADS=1 scripts/run_suite.sh tests/test_principia_observation.py tests/test_principia_history_capsule.py tests/test_vitriol_index.py
PYTHONHASHSEED=149 python -m experiments.vitriol_observation_reference
```

## Rerun on merged #187

Source `6a216dc67b6d465d6d06b64e616e95beb7a4214a` is aligned with main
`f7b264a5ae30d5595d3f9f2f91961368dcb2a54e`. The
[marked and observer tests](v4-aligned.txt) passed 108 cases with zero
skips. The [new run](v4-aligned.json) observed 169.50 ms direct versus
30.91 ms indexed medians at 9,840 attempts and all 463 ordered words.
Both returned the same checked output digest. The short case was faster
in this run but slower in the integrated preview. Retain the direct
default. The shared machine was also running other jobs.

```bash
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
PY="$(command -v python)" scripts/run_suite.sh tests/test_{principia_*,vitriol_*}.py
python -m experiments.principia_marked_benchmark
```
