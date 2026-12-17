# Field test ledger

These are local source-tree results. No release, empirical, browser or
hosted-CI gate is inferred from them. The implementation remains a
synthetic compartment and spatial research lane.

| Local commit | Scope |
|---|---|
| `0e2a1635f341e573b4dbaa9bacab1119d1bfe3b0` | Recovered baseline with XXV reactive grid and grain projection. No field builder. |
| `6ba670f92d4f2b7f9c8f02bf422a5721ee22516e` | Numerical and admission controls frozen before implementing the field |
| `a8dbf2666492dda626db02a38aa72af23f680071` | Field module, 63 tests and [raw regression results](tests.txt) |
| `6ad38eeac32e0c4c3855a86bff4d68e74b06bfa9` | Additional circulation control frozen before its experiment |
| `1e2be64f7ba2b6f52319fb8494413ff2f22c4073` | [Ring test](cycles.txt), [benchmark](benchmark.jsonl) and [demo replay](demo.txt). No changes to the field implementation. |

### Observed failures and fixes

The first example smoke check stopped at the state-order guard. XXV's
independent generator enumerates x before y, while the renderer and
inventory wire advance x first within each row. The adapter now permutes
both operator axes and the source vector by the generator's explicit
index. The non-square switched-grid test compares all samples against a
direct row-major neighbor calculation.

The [first analytic run](first-oracle-failure.txt) also failed. The oracle
had used the B equilibrium fraction as A's. From
dA/dt = k_r (A+B) − (k_f+k_r) A with A(0) = 0, the multiplier is
(A+B) k_r/(k_f+k_r) = 0.002 mol. The original check used 0.008 mol.
The corrected test uses the derived formula. No solver, input or
threshold changed for this correction. The log preserves the initial
pytest output with trailing whitespace removed.

### Numerical discrimination

Both Python 3.10.22 and 3.12.14 passed 63 field controls plus the
subsequent ring control. An additional 169 existing XXV reactive grid,
particle, XXIV spatial and VITRIOL tests passed on 3.12.14. No skips
were reported in these commands. The [controls](controls.md) name the
scope and thresholds. The raw logs identify package versions.

| Fixture in `test_vii_field.py` | Observed discrimination |
|---|---|
| `test_non_square_switched_grid_with_boundaries_and_hostile_topology` | Monolithic trajectory compared to DOP853 with independent assembly. Max discrepancy 2.105e-12 mol. Closing the valve in the reference raised it to 4.307e-4 mol. |
| `test_neumann_strip_spatial_convergence` | Continuum RMS concentration error ratios 3.814 and 3.953 for 2, 4 and 8 cells. The discrete eigenmode met its own tolerance. |
| `test_noncommuting_splitting_convergence_and_negative_control` | Endpoint discrepancy ratios for 4, 8 and 16 steps were 2.072 and 2.037 for Lie and 3.994 and 3.999 for Strang. |
| `test_replay_recomputes_mutants_with_fresh_self_hash` | Fourteen altered records failed after recomputing their self-hashes. Replacing a whole valid experiment failed against the external pin. |
| `test_full_grid_output_contract` | A 36-cell, 24-step, four-stage run yielded 28 frames and 60 oriented faces each. All cell grain representations recomposed exactly. |

For the separate `test_vii_field_cycles.py` control, the eight-edge
perimeter encloses an isolated center. Its open graph has one independent
cycle. Closing the valve cuts it to a path. With common V and uniform k
per species, the signed sum of transfers around a cycle telescopes.
In the open case the absolute A residual was below 2e-20 mol on both
tested environments. The forged B circulation had an exactly zero
incidence change at every cell yet a cycle sum of 1/131072 mol.
This offline check is specific to a homogeneous ring. Heterogeneous
conductances would require appropriate weighting.

### CPU samples

The [Linux harness](benchmark.py) recorded a 1.73 s import and a
3.58 s first example run under concurrent load. Four in-process example
replays each performed the full solve and comparison in 1.12–1.48 s.
The larger monolithic run took 15.58 s wall time and 9.09 s process CPU.
It emitted 403547 bytes. Peak process RSS through the larger replay
was 102276 KiB. These are individual timings on a shared host. They
establish neither a speedup nor a portable upper bound. No result cache,
resolution change or animation shortcut is used. In the smaller Strang
case a 9.37e-17 mol ledger residual coexisted with a 5.14e-6 mol sampled
state discrepancy. A small conservation error cannot certify step size.

Reproduce from the repository root in each applicable environment.

```bash
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
sha256sum -c docs/research/vitriol/field/sources.sha256
python -m pytest -q -s -rs -p no:cacheprovider experiments/sandbox_foundation/tests/test_vii_field*.py
python -m pytest -q -rs -p no:cacheprovider experiments/sandbox_foundation/tests/test_{xxv_reactive_grid,xxv_particles,xxiv_spatial_grid,vitriol_*}.py
PYTHONPATH=. python docs/research/vitriol/field/benchmark.py
```

The [example](README.md) ran with PYTHONHASHSEED=17 and was replayed
in a second 3.12 process with PYTHONHASHSEED=9241 using the same installed
dependencies. Both yielded the same record pin. The reference residual
on the ring differs between Python environments. Cross-version bitwise
equality is outside this result.

### Next discriminators

Exercise signed histories against independently recorded internal solver
substeps on noncommuting switched stages. Check flux-specific error
separately from state error. Extend geometry only with explicit area,
distance and diffusion provenance. Any externally sourced local chemistry
needs its own admission tests and evidence. The current synthetic
controls establish no measured spatial validity, thermal capability,
checkpoint recovery or stable 2.0 foundation for spatial beta.
