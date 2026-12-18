# Field restart verification

Base `47da18f6bdb84b6942ab9297e3a91d55cb52dc03`. The
[protocol](SCOPE.md) and missing-module test were frozen at
`f5544ef8408be8bb0bfe36f48de57377933685a2`.
[Initial red](red.txt). An intermediate counting probe looked up `dt`
on the coupled integrator. That boundary actually receives `n_steps`
and duration. The corrected probe checks the exact ordered step counts.
[Earlier probe failure](meter-pre.txt).

The implementation at `195c00cee5b812bccd8adcec7e3537ffa44b18a5`
passed [23 restart tests plus 134 impacted tests](regression.txt) on
Python 3.12.14 with no skips. The [source tests](../../../../experiments/sandbox_foundation/tests/test_vii_field_restart.py)
include distinct interpreters for CLI start, verify, wrong-pin refusal and
resume, and a larger four-stage scenario. A modified interior observation
with recomputed chain hashes fails against a retained pin and fails fresh
prefix integration. Suffix parity with direct execution covers Lie, Strang
and monolithic integration, raw signed material histories, both frames at
a valve switch, exact grain remainders, references and final record hashes.

## Work measured

The [counter harness](measure.py) observes actual
`CoupledWorld.integrate` calls and field reference stages separately.
[Raw measurements](measure.json) come from one warm Linux process. The
two-cell case has nonzero source, sink, solid release, reversible conversion
in one cell and a closed, open, closed valve schedule. Each number below is
a single observation under shared CPU load.

| Operation | Physical step counts per call | Reference stages | CPU ms | Elapsed ms |
| --- | --- | --- | ---: | ---: |
| Uninterrupted | 2, 3, 1 | 0, 1, 2 | 196.244 | 402.073 |
| Pause after two stages | 2, 3 | None | 171.348 | 411.856 |
| Trusted resume | 1 | 0, 1, 2 | 108.541 | 278.534 |
| Verify outside bytes | 2, 3 | None | 217.057 | 579.086 |

The 3,046-byte checkpoint resumes to the exact 13,622-byte uninterrupted
native record. Peak process RSS reached 101,392 KiB. Pausing and resuming
cost more in total here than uninterrupted execution. The measured benefit
is avoiding already completed physical solves after interruption. Reference
projection covers the full trajectory after resume. Verification of outside
bytes reexecutes the prefix with the same numerical engine and is distinct
from the affine reference calculation. No claim about general speed,
spatial convergence, empirical support or cross-machine portability follows.

## Reproduce

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONPATH=.
T=experiments/sandbox_foundation/tests
python -m pytest -q -rs -p no:cacheprovider "$T/test_vii_field_restart.py"
python docs/research/vitriol/field-restart/measure.py
python -m pytest -q -rs -p no:cacheprovider "$T/test_vii_field.py" \
  "$T/test_vii_field_cycles.py" "$T/test_xxv_reactive_grid.py" "$T/test_xxv_particles.py"
```

Reproduce historical hashes in the pinned tree. An integrated source tree
with additional kernel files intentionally changes source and record pins.

A second [Python 3.10.22 run](restart310.txt) passed the 23 restart cases
on this host. Each interpreter verified its own checkpoints. Different
runtime versions deliberately reject one another's checkpoints.
