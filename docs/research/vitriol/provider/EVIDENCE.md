# C · local verification

[Preregistration](SCOPE.md) at `2210f4ac6214c19970dc6f21b19a11f63edbe962`
preceded execution. Implementation at
`d948a9afa686ed065eeced13c2cd6983ba0dad8b`. The initial red test could not
import the absent module. An intermediate import read the public identity
function instead of its module. Explicit module resolution fixed the source
pin. An extra work-meter test first tried an implicit unbounded budget, which
the verifier correctly refused. The corrected control uses the default budget,
then tests the measured limit and one unit below it.

* [Impacted suite](regression.txt) at the implementation commit passed 200
  tests, no skips. The same example pin reproduced under hash seeds 7 and 99.
  The passing #130 and #168 defect pins explicitly reproduce the legacy
  search-key and localized-bond collapses. #105 remains a representation
  gap. The marked research controls do not repair the released path.
* At `9962476116dd7e6eb88b81c4cb94e6ef3e35857b`, the additional threshold
  test passed on Python 3.12. [Clean-source replay](portable.txt) regenerated
  the 3.12 CLI example byte for byte under Python 3.10.22 without RDKit.
  All 56 provider tests passed there. The archive used the tracked
  `smartchem`, `experiments/principia`, provider modules, marked relay,
  experiments package initializer, project metadata and provider tests.
  This exercises a checkout. The wheel excludes experiments.
* [RDKit reference](reference.py) and [output](reference.json) check all
  14 node graphs with reversed numbering, both atom-map directions for
  every mark, local isotope and charge balance, and independent E/R/S labels.
  The checker shares spellings, uses an independent parser and remains a
  structural comparison. [Earlier identity cohorts rerun](identity.json).
* The tests reject cis, omitted, contradictory, mirrored, isotope-shifted,
  locally recharged, constitutionally changed and deuterated inputs. One
  deliberately permuted H assignment passed the raw bond edit check but
  failed the designated lineage check. Rehashed graph and search mutations
  failed direct replay. An independent signed word enumerator checked 48
  seeded cases, all cutoffs through a two-layer single-water search, repeated
  moves, multiple orders and a mixed partial search.

## Reproduce from checkout

```sh
export OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONPATH=.
D=docs/research/vitriol/provider
PY="$(command -v python)" scripts/run_suite.sh \
  tests/test_principia_{carrier,history,history_interface,reach_xxvi}.py \
  tests/test_vitriol_marked.py tests/test_cot_identity_168_xxvi.py \
  tests/test_stereo_search_identity_130_xxvi.py tests/test_configuration_identity.py \
  tests/test_identity.py tests/test_resonance_identity.py tests/test_vii_provider*.py
python -m experiments.vitriol_identity_reference
python "$D/reference.py"
PYTHONHASHSEED=0 python "$D/benchmark.py"
```

The independent chemistry checks require RDKit. The suite and benchmark
need no RDKit. The commands include the work-meter test on current source.

## Measured scope

[Benchmark](benchmark.py) and [raw samples](benchmark.json) use a fresh
Linux worker per case and mode. First invocation after imports, then nine
warm repetitions. The per-call cache starts empty every time. Timings include
relation setup, verification accounting, execution and output encoding.
Warm p95 is nearest rank, hence the maximum of nine. Values below are
milliseconds, direct / indexed. The shared cloud host was contended.

| Stock | Attempts | Hits | Warm median | Warm p95 | Median CPU |
| --- | ---: | ---: | ---: | ---: | ---: |
| Empty | 12 | 0 | 51.459 / 23.153 | 68.870 / 44.371 | 24.168 / 23.064 |
| Tiny | 12 | 0 | 27.464 / 85.638 | 51.933 / 152.600 | 22.411 / 26.810 |
| Repeated | 300 | 240 | 76.090 / 37.139 | 104.457 / 55.287 | 27.682 / 17.287 |
| Mixed | 4096 | 1788 | 209.377 / 151.725 | 254.182 / 306.472 | 86.522 / 103.373 |

Canonical work was 2836 in each case and ordered output bytes agreed.
Mixed search stopped incomplete with five words. The process high-water
mark was 18,944 KiB throughout. Isolated Python retained bytes in the
mixed case rose from 104,168 to 538,832 while indexed. The cache persists
zero bytes to disk. No hits occurred on empty or tiny workloads, exposing
substantial timing noise. The observed repeated-stock win and mixed CPU
regression give no defensible general break-even rule. Direct remains
default. No automatic routing, release qualification, physical validation or
performance guarantee follows from these local probes.

Next discriminator for a broader domain is a genuinely independent model
admission with named material, phase and unit conversion checks. No draft
from this relation currently qualifies. [Residual donor review](DONORS.md).
