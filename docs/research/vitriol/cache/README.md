# O · isolated event-cache qualification

The cache reduced median warm wall **and** CPU time on six of seven fixed
workloads. Tiny requests showed a regression, several cold calls slowed down,
and a held-out ester had worse tail latency. Keep direct execution by default.
This experiment changes no package files or distribution contracts.

## What ran

The [frozen protocol](SCOPE.md) starts at
`0850a08a8320641fe9b66872b3e5a53811708c35`. The
[runner](../../../../experiments/principia_event_control.py) makes two private
exports. Both begin with #190
`f598aa2a00d73a617be53a7c6d0b7832510924ad`. One overlays **only**
`event_cache.py`, `event_search.py` and `verification.py` from #184
`a3cdb09b9f83c7cf1529879c00e2a466428a2030`. The [receipts](measurements.json)
pin individual file hashes. Both exports use the same 1.6.1 recognition
code. The four modes are the untouched baseline, candidate fallback,
candidate with reuse explicitly disabled, and candidate with reuse enabled.
Source exports are deleted automatically. No donor worktree writes.

Each verification context meters an entire search from scratch. Before
timing, a new comparator independent of the donor harness checks all
dataclass fields, including advisory fields, explicit types, route order,
multiplicity, truncation and the complete work ledger. A separate recognition
pass runs on every returned step. The comparator uses SHA-256 over typed
literal values plus individual receipt fields and ordered digests. The
experiment tests parity with baseline semantics. Recognition uses the same
authority in each worker and cannot establish independent chemical truth.

Eleven sequential requests share a cache during preflight. Reversing literal
indices changed the expected graph evidence and work. Changing stock changed
the accepted routes. Lowering match budget caused truncation. Returning to
the original request reproduced its full result. Every positive work count
here exceeded one. A limit one unit below each observed count refused in
every mode. [Mutation tests](../../../../tests/test_vii_event_control.py)
distinguish reordered, duplicated, retyped, recharged and advisory changes.

**Failure retained.** The one-route ring case with cap one was complete.
The first assertion expected saturation incorrectly. The baseline checks
overflow upon encountering a further distinct route, after deduplication.
The [additional probe](overflow.json) at
`f8abb18398d0be5553476ddcda51a32d0b0ba408` uses the known donor scission
fixture. Two routes required 10,975,033 units. Limiting the request to one
route retained the first, reported overflow and required 10,846,871 units.
Restoring the cap recovered the original bytes and work. Other depth
limits keep the two-route result incomplete. This probe is untimed.

## Timings

[Raw samples](measurements.json) were collected with the runner at
`5a4b822336f549a5b74800587ed892c56304b50a`. One process per workload and
mode on shared four-CPU Linux, single BLAS and OpenMP thread. One first search
after imports and input setup, followed by nine warm calls. A new verification
context starts each call. Timing excludes output encoding and recognition.
Warm p95 is the largest of the nine observations. Times below are
milliseconds, direct / reuse. Hits count retained entries across all ten calls.

| Workload | Cold wall | Warm median wall | Warm median CPU | Warm p95 wall | Hits / misses | Extra calls |
| --- | --- | --- | --- | --- | --- | ---: |
| Already stocked | 0.546 / 0.521 | 0.255 / 0.261 | 0.257 / 0.263 | 0.713 / 0.520 | 0 / 0 | — |
| Ring | 22.930 / 40.029 | 7.394 / 2.789 | 7.399 / 2.793 | 8.350 / 3.360 | 72 / 8 | 5 |
| Match-starved | 24.772 / 30.391 | 4.379 / 1.122 | 4.384 / 1.125 | 5.202 / 1.364 | 72 / 8 | 4 |
| Symmetry null | 5.203 / 5.367 | 2.886 / 0.567 | 2.888 / 0.568 | 3.953 / 0.719 | 72 / 8 | 1 |
| Inverse cycle | 32.832 / 38.146 | 15.441 / 3.085 | 15.445 / 3.089 | 40.129 / 3.840 | 144 / 16 | 1 |
| Ester | 123.308 / 142.557 | 29.111 / 15.658 | 29.117 / 15.664 | 34.228 / 17.777 | 9 / 1 | 2 |
| Second ester | 1180.629 / 1368.160 | 42.141 / 22.988 | 42.149 / 22.993 | 52.997 / 72.100 | 9 / 1 | 10 |

Extra calls estimate amortization after a cold call. Divide the excess of
setup plus first wall time by the observed warm median wall saving, rounding
up. This assumes repeated identical requests and stationary costs. The
second ester estimate extrapolates beyond nine warm samples. The host was
contended and this sample cannot support an automatic routing threshold.

Peak process RSS across all four modes reached 26,620 KiB. The largest
observed retained inventory in reuse mode was 16 entries and 148 graph
units on the inverse cycle. Graph units exclude Python allocator and
closure overhead. Persistent cache size was zero. Literal expansion reuse
does not certify recursive reuse under changed stock or ancestor constraints.
A [separate capacity test](pressure.py) under the isolated candidate fallback
and reuse paths varied match budgets from 1 to 12 and repeated 1. Entries
reached 32. The repeated request incurred fresh misses and still reproduced
all evidence. Clearing reset counters. A synthetic oversized label bypassed
retention with identical results at 95,859 canonical work units.
[Raw capacity evidence](pressure.json). Larger multi-context contention,
custom registry and source replacement controls remain for any production
candidate. The observed hit ratios do not bound cross-user retention.

## Replay

From a trusted checkout containing both git objects and a development Python
environment, use the following commands. The benchmark uses temporary files
and fresh isolated Python workers. The normal regression suite requires
neither donor commit objects nor the optional cache.

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
python experiments/principia_event_control.py > measured.json
python experiments/principia_event_control.py --overflow > overflow.json
PYTHONPATH=. python docs/research/vitriol/cache/pressure.py > pressure.json
PY="$(command -v python)" scripts/run_suite.sh tests/test_event_search_123.py \
    tests/test_event_search_probe.py tests/test_principia_event_rank.py tests/test_vii_event_control.py
```

[Regression receipt](regression.txt). The [historical 90 s timeout](historical-timeout.txt)
is separate. Retrying just its failed cell from the **original** #184
checkout with a 360 s wall limit [matched all seven frozen columns](historical-retry.json),
including 64,881,402 canonical units. The interrupted historical sweep was
not completed. Reproduce that one comparison from the donor root with
`PYTHONDONTWRITEBYTECODE=1`, `PYTHONHASHSEED=0` and the same thread settings.

```python
import json
from experiments.principia_event_cache import FROZEN_COLUMNS, FROZEN_REFERENCE, sample

name = "holdout_convergent_boundary"
expected = json.loads(FROZEN_REFERENCE.read_bytes())["cases"][name]
observed = sample(name, "original-warm")
for key in FROZEN_COLUMNS:
    assert observed[key] == expected[key], key
```
