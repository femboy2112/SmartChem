# VITRIOL II P3 • sampled, switched affine histories

The [resolver](../../../../experiments/sandbox_foundation/affine_trajectory.py) checks each requested inventory against the unsplit model. It preserves consecutive faces of a switch, including different stage and source identities at the same time. The [#188 endpoint path](../green.md) is unchanged. This is research software for trusted Python callers in a clean source checkout.

## Reproduce

Use a development environment with NumPy, SciPy, pytest and Ruff. From the repository root run

```bash
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
python -m experiments.sandbox_foundation.affine_trajectory_probe
PY="$(command -v python)" PYTEST_ARGS="-q -p no:cacheprovider -rs --tb=short" bash scripts/run_suite.sh experiments/sandbox_foundation/tests/{test_vii_affine*.py,test*green*.py,test_general_coupled_xv.py,test_general_kernel*x*.py,test_xxv_reactive_grid.py}
ruff check experiments/sandbox_foundation/{affine_trajectory*.py,tests/test_vii_affine*.py}
```

For a small example, change the two gaps in the first stage and inspect how many macrosteps the contract needs. Each interval is a duration in seconds, not an absolute time.

```python
from experiments.sandbox_foundation.affine_trajectory import (
    Stage, TrajectoryContract, resolve_trajectory, verify_trajectory,
)
from experiments.sandbox_foundation.general_coupled import Compartment, CoupledWorld, ExternalBoundary
from experiments.sandbox_foundation.general_kernel import ChemicalSystem, Species

a = Species.of("A", {"X": 1})
vessel = Compartment("v", ChemicalSystem([a], []))
feed = ExternalBoundary("feed", "v", a, "feed", rate=0.125)
on = Stage(CoupledWorld([vessel], boundaries=[feed]), (0.125, 0.375))
off = Stage(CoupledWorld([vessel]), (0.5,))
contract = TrajectoryContract(1e-8, 1e-7)
result = resolve_trajectory((on, off), {}, contract)
assert verify_trajectory((on, off), {}, contract, result)
print(result.status, [trial.steps for trial in result.trials])
for frame in result.frames or ():
    print(frame.time_s, frame.side, frame.amounts_mol, frame.reference.radius_mol)
```

The solver accepts at most 16 neutral inventory slots, 16 observation gaps across all stages, 32 macrosteps per gap and trial, 16 reference subdivisions per gap and 64 Taylor terms. Earlier Green channel, rate, numerical resolution and positivity checks still apply. Unsupported models, invalid inputs and failed signed audits raise ValueError. Exhausted reference or trial budgets give INCOMPLETE_REFERENCE or INCOMPLETE_STEPS. Only WITHIN_TOLERANCE exposes accepted frames. Rejected histories remain available as diagnostics. An inconclusive upper bound does not establish that the true error exceeds tolerance.

## Why amplification is at most one

Write the exact model on each gap as \(y'=Ay+b\) in moles. Matrices use exact fractions of the represented binary64 declarations. Let \(w_i>0\) be the total atom count of species \(i\), and \(\|u\|_w=\sum_i w_i |u_i|\). The resolver requires identical ordered inventory identities, volumes and temperature across stages. It checks every generator for nonnegative off-diagonals, a nonnegative source, zero final augmented row and \(w^TA\le0\) column by column. Fragmentation, passive exchange and unimolecular conversion preserve the weighted total. Reservoir removal can decrease it.

For \(t\ge0\), choose \(s\ge0\) with \(A+sI\ge0\) entrywise. Then \(e^{tA}=e^{-ts}e^{t(A+sI)}\ge0\) by the exponential series. Thus \(\frac{d}{dt}w^Te^{tA}=w^TAe^{tA}\le0\). For signed differences,

\[
\|e^{tA}u\|_w\le w^Te^{tA}|u|\le w^T|u|.
\]

The affine forcing cancels in differences. A product of these maps in any order preserves the bound because no inventory jump occurs at a switch and the norm stays fixed. No commutation is required. The bound \(L=1\) is exact as an upper bound. An unweighted slot maximum can grow by \(2(1-e^{-t})>1\) for a unit-rate dimer splitting into two monomers.

### Numerical reference and representation terms

- **Numerical reference.** Use the [#188 exact Taylor action and geometric remainder](../green.md) on each dyadic subdivision starting at a binary64 center. Given its exact partial sum \(p\) and per-slot remainder \(r\), recenter to \(c_i=\mathrm{binary64}(p_i)\). The weighted numerical radius advances by at most \(\eta=(\sum_i w_i)r+\sum_i w_i|c_i-p_i|\). Compute the recentering loss exactly. Carry the full previous radius forward by contractivity. Retry failed subdivision schedules from the previous certified sample. The Taylor remainder target is \(a/(8 \sum_i w_i\,N\,m)\) per subdivision for absolute tolerance \(a\), total gap count \(N\) and subdivision count \(m\). Count recentering separately even for a terminating polynomial.
- **Initial representation.** The optional initial_radii_mol mapping supplies nonnegative symmetric binary64 radii \(r_i^0\) around initial amounts, in the same nested compartment/species mapping. Require \(r_i^0\le y_i(0)\). Carry \(I=\sum_iw_i r_i^0\) unchanged.
- **Parameter representation.** A stage may declare upper bounds \(d_A\) on \(\|\Delta A\|_w=\max_j\sum_i w_i|\Delta A_{ij}|/w_j\) and \(d_b\) on \(\|\Delta b\|_w\) via operator_error_per_s and source_error_atom_mol_per_s. The claim about an intended alternate declaration is conditional on these being actual upper bounds. For a perturbed solution \(z\) over a gap \(h\) with initial norm at most \(M_0\), variation of constants with the nominal semigroup gives \(\sup\|z\|_w\le M_0+h(\|b\|_w+d_b+d_A\sup\|z\|_w)\). Require \(h d_A<1\). Hence use \(M=(M_0+h(\|b\|_w+d_b))/(1-hd_A)\) as the next norm bound and add \(h(d_A M+d_b)\) to the separate propagated parameter error \(P\). Start with \(M_0=\|y(0)\|_w+I\) and \(P=0\). Thus simultaneous initial and parameter deviations, including their interaction, are covered. Nominal positivity follows from the matrix checks. Norm bounds alone impose no positivity or chemical admissibility on hypothetical perturbed coefficients.
- **Outward arithmetic.** All bound arithmetic is rational. Accumulated numerical, norm and parameter bounds round upward to multiples of \(2^{-256}\) by exact integer ceiling to limit denominator growth. The first omitted term and all comparisons use exact fractions. Defaults cover only represented inputs. These budgets do not infer missing uncertainty estimates from measurements, parameter fits or model adequacy.

For accumulated numerical reference error \(E\), every exact sampled amount lies in the uniform box with radius \(R=(E+I+P)/\min_i w_i\) around the reference center \(c\). For the trajectory actually returned by the signed solver \(x\), require at every frame, including both sides of every switch,

\[
\max_i\frac{|x_i-c_i|+R}{a+b_{\rm rel}\max(0,|c_i|-R)}\le1.
\]

This is sufficient by the triangle inequality. The reference never restarts at the solver's approximate state. A failed trial doubles the common macrostep count and reruns the entire history. This checks sampled inventories only. No continuous-time interpolation, integrated channel error, empirical validation, nonlinear dynamics, arbitrary state jumps, fast projections, charged systems or bulk flows are certified.

## Evidence and replay

The stage pins bind declared stage order and timing, world execution certificate, evidence labels, elementary flags, parameter allowances and source module hashes. The trajectory pin additionally binds starting inventories and radii and all tolerances and caps. Every trial preserves signed reaction, transfer and boundary histories. Verification regenerates the history under the caller's expected declarations and checks typed equality including failed trials. This is same-build replay. It does not authenticate the author, isolated Python process or numerical library binaries. Source changes may intentionally change pins, including integration with other kernel work.

| Event | Source or receipt |
| --- | --- |
| Baseline #188 | 196f9bbddc705418de44e55d4f57291b501e47fa |
| Initial [registration](preregister.md), [missing API](baseline.txt), implementation | 997e15f, ff04be5, 90b9f96 |
| Additional preregistered terminal masking, recentering and rate-source controls | e60750b, f0d70e6 |
| [Two failing hostile controls](hostile.txt) for evidence-only changes and restored negative budgets | 46f648e |
| Evidence binding and budget revalidation, [probe](../../../../experiments/sandbox_foundation/affine_trajectory_probe.py), [tests](../../../../experiments/sandbox_foundation/tests/test_vii_affine_trajectory.py), [numerical receipt](observed.json), [local regression logs](regressions.txt) | 0bced200219695683c27e2b333fcc57ad10d30dc |

The first switched control accepted four Strang steps per gap. Reversing stage order required eight, with final right-cell A changing from about 0.10846 to 0.13729 mol. Across the terminal masking control, the maximum ratio bound was 118.70 while the terminal ratio bound was just 0.06875 or less. The one-step trajectory correctly remained incomplete. The stiff reservoir used four subdivisions on its first gap. Removing subdivision at the same term cap exhausted the reference budget. Independent hand-assembled floating exponentials and 80-digit decimal controls check the declared model. The numerical proof rests on the rational enclosure.

Next discriminator for broader certification is an independent schedule with an actual inventory reset or nonlinear state projection. Such a transition would require its own validated map, local residual bound and amplification factor before crossing the event.
