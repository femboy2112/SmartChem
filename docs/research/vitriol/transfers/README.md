# Signed transfer on the transport part of each tracer step

[transfers.py](../../../../experiments/vitriol/transfers.py) returns a **reconstruction** of the net signed face transfer in mol. The solver stores no internal face accumulator. What can be recovered directly is the input and output inventory of each native transport subflow and the change of each native external accumulator on replay. The gradient structure of this particular transport model then identifies the internal face values up to numerical closure defects.

This optional source-checkout path leaves the ordinary field wire, renderer and solver unchanged. Use a development environment with NumPy and SciPy.

```python
from experiments.vitriol import field, transfers

spec = field.example()
record = field.run(spec)
receipt = transfers.history(spec, record)
assert transfers.verify_history(spec, record, receipt)
first = receipt["steps"][0]
for face in first["faces"]:
    print(face["tail"], face["head"], face["transfer_mol"]["A"])
```

Each global step has one row. Stage is zero-based and step is the global index of the ending sample. Every internal face retains its orientation and open, wall or valve state. Positive transfer points tail to head. Positive port changes point into the cell. Closed faces and immobile S carry zero. Each face has separate reconstructed and dense-observation numbers. A positive net transfer does not count microscopic crossings or exclude counterflow at some time inside that interval.

## What is reproduced

1. Require the expected specification and exact [field replay](../../../../experiments/vitriol/field.py). Recompile through the same [XXV backend](../../../../experiments/sandbox_foundation/reactive_grid_xxv.py#L565-L641) and retain its segment duration divided by its step count, including binary64 roundoff. The cumulative external state starts at zero for each stage and continues through every flow within it.
2. The [capture subclass](../../../../experiments/vitriol/transfers.py#L98-L109) delegates to the unchanged [native sub-integrator](../../../../experiments/sandbox_foundation/general_coupled.py#L829-L859) and inherits the [step scheduler](../../../../experiments/sandbox_foundation/general_coupled.py#L1026-L1046). It observes the states entering and leaving transport. Lie uses reaction then transport. Strang uses half reaction, full transport and half reaction. A reaction-only flow must leave the port accumulator bitwise unchanged. Require identical replay world certificates, ordered slots, sampled amounts and final native external balance. Signed port changes use exact differences of represented accumulated values before display rounding.
3. The same calculation applies to monolithic transport with no reactions. Refuse monolithic simultaneous reactions because this implementation requires a distinct transport inventory change. Only supported tracer fields are admitted. No extension is made to projected liquids, thermal models, charged transport or advection, arbitrary geometries, heterogeneous edge coefficients, or external equipment.
4. No extra differential variables enter any native BDF solve. Extra variables could change the error controller, internal steps and output. The public solver never saved a hidden per-edge variable that this method could read back.

## Unique gradient on each subgraph

For one mobile species form the oriented incidence matrix \(D\) with +1 at the tail and −1 at the head. Omit closed faces. All cells have volume \(V\) and every opened edge of this species uses the same fixed conductance \(k>0\). Instantaneous face flow is \(kD^T n/V\). Its time integral remains a gradient. For exact transport endpoints \(x,y\) with signed external input \(e\), the divergence of that integral is \(r=x+e-y\). Conservation alone leaves the cycle space \(\ker D\) undetermined. A divergence-free gradient \(D^T p\) must vanish, since \(p^T DD^T p=\|D^T p\|^2\). Hence divergence plus the stated constitutive structure uniquely determines a compatible signed transfer.

Native binary64 samples can have a defect. On each connected component compute the exact rational mean \(m\) of r, separately for each species. Solve \(DD^T p=r-m\), pinning one potential per connected component. The reduced Laplacian is positive definite. [Rational elimination](../../../../experiments/vitriol/transfers.py#L39-L75) returns \(q=D^T p\) with exactly the stated divergence. Isolated vertices keep their entire defect. A zero conductance removes every edge for that species. No material is moved to absorb imbalance or to connect components. The component mean is the orthogonal constant part, so the solution uses the closest compatible divergence in the ordinary Euclidean norm. This is the sense in which the reconstruction is unique. It does not assert that a floating BDF implementation internally accumulated these exact numbers.

Require exact equality of the residual and the separately retained component means before display rounding. Recompute the local residual over **serialized** face and port amounts, and compute fundamental cycle defects by a spanning forest, all with exact fractions of represented values. Require the maximum local residual, maximum absolute component mean and maximum fundamental cycle defect individually at most \(10^{-12}\) mol. Check the final external ledger in its original accumulation order and separately compare the exact sum of displayed port deltas to it at \(10^{-12}\) mol. Record rounding and residual maxima as upward-rounded display values. These absolute audit gates do not imply relative accuracy at arbitrarily small inventories.

## Dense cross-check

[Repeat the transport flow](../../../../experiments/vitriol/transfers.py#L111-L143) with the same state dimension, RHS, initial port state, solver and tolerances, requesting piecewise BDF dense output. Require the full endpoint, including external accumulators, to match the native subflow bit for bit. Require contiguous pieces of degree one through five and at most 4,096 pieces per transport subflow. Integrate the linear constitutive law using three-point Gauss–Legendre quadrature on each piece. The rule integrates polynomials through degree five exactly in real arithmetic. The actual estimates are floating point, and the interpolant is a numerical approximation. Require agreement with each reconstructed face and each native port within \(2\cdot10^{-10}\) mol. Refuse a changed endpoint, unsupported interpolator, failed audit, changed source, oversized record or missing step.

This cross-check shares the native transport RHS and BDF implementation. Independent two-cell analytic solutions in the [tests](../../../../experiments/sandbox_foundation/tests/test_vii_transfers.py) check orientation, noncommutation and timing. For left-only conversion at 0.5 s⁻¹ followed by unit-time transport, the A transfer is \(0.01 e^{-0.5u}(1-e^{-0.5})/2\) mol for initial left A of 0.01 mol, conductance 0.25 L/s and unit volumes. Lie uses \(u=1\) and Strang uses \(u=1/2\). Both tests distinguish this integral from the field's separate unsplit exponential reference. No continuum, physical, between-sample or general solver-accuracy guarantee follows.

## Evidence and reproduction

The [controls](preregister.md) at 8ff2874 and [missing module](baseline.txt) at 81feb97 preceded 174762b, on baseline 47da18f6bdb84b6942ab9297e3a91d55cb52dc03. The additional controls at 7bdff9c led to the [four-port failure](multiport-red.txt) at 35903fd. Python 3.12's compensated float sum did not reproduce the native sequential accumulation. Commit 855a9bdfd79978ecd2bbc7d927fa9be87c67a089 restores that order and verifies displayed port corrections separately. The [raw 4 × 3 receipts](observed.json) include stage pins, every step, actual signed ports where present, reconstructed and dense face diagnostics, environment, timings and hashes. The [local tests](regressions.txt) also reject one-ULP endpoint and sample changes and a rehashed circulation invisible to divergence.

| Split | Largest serialized local residual, mol | Largest cycle defect, mol | Largest dense difference, mol | Dense pieces | History including replay |
| --- | ---: | ---: | ---: | ---: | ---: |
| Lie | 1.46 × 10⁻¹⁷ | 7.12 × 10⁻²⁰ | 3.01 × 10⁻¹³ | 531 | 3.19 s |
| Strang | 1.46 × 10⁻¹⁷ | 5.93 × 10⁻²⁰ | 3.03 × 10⁻¹³ | 535 | 3.22 s |

Residuals in the table are rounded up. Times are single shared-host wall observations. Regenerate receipts on integration because kernel edits change source identities. For further coverage, challenge reactive monolithic cases with a separate identifiable treatment of reaction channels before admitting those histories.

```bash
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
python -m docs.research.vitriol.transfers.probe
PY="$(command -v python)" PYTEST_ARGS="-q -p no:cacheprovider -rs --tb=short" bash scripts/run_suite.sh experiments/sandbox_foundation/tests/{test_vii_transfers.py,test_vii_field.py}
ruff check experiments/vitriol/transfers.py experiments/sandbox_foundation/tests/test_vii_transfers.py docs/research/vitriol/transfers/probe.py
```
