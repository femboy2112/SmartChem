# A sampled error bound for the switched spatial tracer

The optional [field certificate](../../../../experiments/vitriol/field_bound.py) encloses the maximum absolute amount error over A, B and S in every cell at every reported macrostep and on each side of every switch. The reference is the **unsplit finite-volume system on the same mesh with exactly the declared binary64 values**. It answers how closely the stored trajectory follows those equations. It does not establish convergence to a continuum solution, empirical accuracy, parameter uncertainty, accuracy between frames, or bounds on fluxes and their integrals. The original field record keeps its independent floating estimate.

## Run from a development checkout

```python
from experiments.vitriol import field, field_bound

spec = field.example()
record = field.run(spec)
proof = field_bound.certificate(spec, record)
assert field_bound.verify_certificate(spec, record, proof)
print(proof["status"], proof["max_state_error_upper_mol"])
```

ENCLOSED means a bound was computed. No application tolerance is presumed. INCOMPLETE_REFERENCE has no maximum bound and no partial frames. Invalid inputs or altered records raise ValueError. The caller supplies the expected specification independently. The verifier fully replays the field record and recomputes the certificate in the same build. Receipt identity covers field and proof source, model, specification, record, budgets, work, frame order, event sides and numerical output. Replaying an incomplete receipt does not produce a bound. These content digests provide no author authentication.

## Derivation

The [P3 proof](README.md) applies with \(w_i=1\) for every neutral synthetic slot. The separate field path handles up to 36 cells, 108 slots and 24 gaps. It certifies stored samples of a replayed solve without rerunning the full P3 adaptive trial sequence. Its generator comes directly from the admitted declaration, independently of XXV's floating generator. For each oriented adjacent pair omitting walls and closed valves, add symmetric rates \(k_A/V\) or \(k_B/V\). Add A ↔ B on reactive cells only, S → A everywhere, constant A inlet and a diagonal A drain \(k_{\rm out}/V\). Each move subtracts and adds the same donor-column rate. Check exact off-diagonal positivity, source sign, zero augmented row and nonpositive homogeneous column sums for every stage. Inventory stays continuous across switches.

Time is \(j\cdot\mathrm{dt}\) with exact represented dt and global integer step \(j\). Store the signed difference between the display clock and this exact time. The compared inventory is the one stored at that index, so implementation and splitting effects are included in the sampled comparison. No claim is made about an interpolated state at a rounded timestamp.

### Integer Taylor action

For a subdivision of duration \(h\), write \(hG=M/D\) with an integer sparse matrix and a positive common denominator. Let \(u_0=C(y,1)\) be the integer augmented input using the largest binary denominator of the recentered coordinates. Start with \(v_0=p_0=u_0\), \(q_0=C\). Iterate

\[
v_{k+1}=Mv_k,\qquad q_{k+1}=q_k D(k+1),\qquad
p_{k+1}=D(k+1)p_k+v_{k+1}.
\]

By induction \(v_k/q_k\) is the exact Taylor term through degree \(k\) and \(p_k/q_k\) is the corresponding partial sum. The omitted term \(v_{k+1}/q_{k+1}\) is evaluated before updating the sum. Set \(d=D(k+2)\), \(N=\|M\|_\infty\). If the omitted vector vanishes, the remainder is zero. Otherwise, when \(N<d\), use \(r=\|v_{k+1}\|_\infty d/[q_{k+1}(d-N)]\). Integer cross products implement exactly the rational tail test, preserving degree, radius, partial sum, sample order and nonzero product count. If the common denominator exceeds 512 bits the direct [rational implementation](../../../../experiments/sandbox_foundation/green_endpoint.py) is used instead. The benchmark also forces the direct path for comparison.

Each subdivision recenters to binary64, adds the exact one-norm of the rounding displacement plus the slot count times \(r\), and rounds the cumulative bound upward by the [P3 rule](README.md). The center always continues from the preceding reference sample. For \(n\) slots, \(m\) total gaps and \(p\) parts in a gap, target \(r\le10^{-12}/(8 n m p)\) mol. Retry from the saved reference with 1, 2, 4, 8 or 16 parts and at most 64 terms per part. Limit the cumulative reference radius to \(10^{-12}\) mol and all attempts together to 1,500,000 sparse nonzero products, including failed subdivisions. This count excludes assembly, BDF execution, replay and output. No time limit is inferred from it.

For stored amounts \(x\), center \(c\) and accumulated radius \(R\), the sampled maximum error bound is \(\max_i|x_i-c_i|+R\). Fraction strings preserve exact values. When conversion to binary64 rounds down, step upward to the next representable float for display.

## Local evidence

- Field source a8dbf2666492dda626db02a38aa72af23f680071 and trajectory 7343faca9b552c5ee039d75feb2cb93ea7adf608 supplied the local integration fixture. The [control registration](field-preregister.md) at 532ac9e and [missing module](field-baseline.txt) at 0cd1d24 preceded ff4d53f. The additional two-sided controls at 2283075 preceded the [tests](../../../../experiments/sandbox_foundation/tests/test_vii_field_bound.py) and [measurement runner](../../../../experiments/vitriol/field_bound_probe.py) at 9f570497b1c040ae45005d37a9c6a464ed43152d.
- The [raw numerical and performance receipt](field-observed.json) records all samples, input specifications, versions, source hashes, exact per-frame bounds, product counts, process CPU and wall time, and peak Linux process RSS. The [regression logs](field-regressions.txt) contain the two interpreter runs. A new integrated source tree changes source pins. Rerun on the exact candidate before promotion.
- The 4 × 3 example used 17,480 nonzero products and 14 frames. The peak reference radius was below \(4.14\cdot10^{-14}\) mol. The sampled maximum upper bound was 0.00000514259191272377 mol. The floating estimate was 0.000005142591897608481 mol. Both direct and accelerated proofs matched exactly. Decimal diffusion, a nonbinary clock, an isolated cell, unequal-to-unit volume, a driven field, a static 36-cell grid, altered records and a deliberately exhausted budget are separate controls.

The measurements below are milliseconds on one shared Linux host after imports. Each method has one first call and five subsequent calls in alternating order. There is no persistent cache. The measurement excludes field replay for both numerical paths.

| Workload | Method | First | Subsequent median | Subsequent maximum |
| --- | --- | ---: | ---: | ---: |
| 4 × 3 | Direct rational | 323.97 | 332.86 | 395.60 |
| 4 × 3 | Sparse integer | 62.47 | 41.90 | 70.92 |
| Stationary one-cell | Direct rational | 0.313 | 0.167 | 0.273 |
| Stationary one-cell | Sparse integer | 0.144 | 0.143 | 0.933 |

The small case had a slower sparse maximum. For the 4 × 3 example one field execution took 2.29 s, standalone replay 1.52 s and certification including replay 1.58 s in separate samples. Peak process RSS reached 96,104 KiB across both workloads. The example certificate occupied 8,770 canonical JSON bytes. These timings do not predict end-to-end performance on other hosts or larger grids. A useful next control is a driven, nearly saturated work budget on a second CPU with independently measured cold process startup and memory.

```bash
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
python -m experiments.vitriol.field_bound_probe
PY="$(command -v python)" PYTEST_ARGS="-q -p no:cacheprovider -rs --tb=short" bash scripts/run_suite.sh experiments/sandbox_foundation/tests/{test_vii_affine*.py,test_vii_field*.py}
ruff check experiments/vitriol/field_bound*.py experiments/sandbox_foundation/tests/test_vii_field_bound.py
```
