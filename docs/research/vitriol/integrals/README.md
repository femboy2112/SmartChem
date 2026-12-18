# How much moved during the step?

[Acceptance controls](controls.md) frozen in
341a7e0b3187324f771372b086e6c0bb90d40e1f. [Implementation](../../../../experiments/vitriol/integrals.py)
and [tests](../../../../experiments/sandbox_foundation/tests/test_vii_integrals.py)
at e424e52c422e4614de7c59e0a926abc80210afc7.

From the root of this research checkout with the package installed, try
a switched tracer, including solid release and reversible conversion.

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
python -m experiments.vitriol field-example > input.json
python -m experiments.vitriol field-run input.json > record.json
python -m experiments.vitriol.integrals record.json > amounts.json
```

Set `scheme` to `monolithic` in input.json before running to exercise the
simultaneous mode. Add `--pin` and the separately retained native record
SHA-256 on import. For an independent expected input, call
`integrals.certificate(spec, record, expected_sha256=pin)` or
`integrals.verify(spec, record, receipt, expected_sha256=pin)`. A matching
incomplete result supplies no bound. Caller-selected trust anchors are
essential. A self-hash alone cannot establish origin.

## What the intervals mean

For each step, each open face has signed net A and B amounts in mol,
positive from tail to head. Negative indicates reverse transfer. Intervals
crossing zero give no direction. Closed faces have exactly zero transport.
Every cell also has the two gross A ⇄ B conversions, S → A release,
positive boundary feed and signed nonpositive A outlet. The local reaction
channels remain visible at dynamic equilibrium, when large opposing
transfers can cancel. Time labels are exact rational multiples of the
declared binary64 step in seconds. The topology is that of the stated
stage on the interval of integration. An instantaneous valve change
adds no mass impulse.

These are reference integrals of the **unsplit discrete equations**, using
the inputs of a verified run. The solver's internal face amounts were never
recorded. Lie and Strang runs can differ from these reference amounts.
No statement about BDF trajectory accuracy, any splitting substep,
accuracy of model parameters, continuum error, physical prediction or
measurement uncertainty follows. The units refer only to synthetic
tracer accounting. This entry point leaves the original solver, replay
contract, transfer reconstruction and UI unchanged.

## Why the construction works

Write the stage equation as x′ = A x + b. All off-diagonal coefficients
are nonnegative, and every column sum is nonpositive. The only sinks are
external exits. The field generator checks these conditions before any
augmentation. Shifting A by a sufficiently large positive scalar multiple
of the identity makes the exponential series termwise nonnegative, and
the scalar shift factors back out. Hence nonnegative initial stocks and
feeds preserve the positive cone. A nonnegative homogeneous solution has
nonincreasing sum. Applied to each coordinate unit vector, this bounds the
induced 1-norm of exp(tA) by one. This argument does **not** apply to the
augmented system.

Append J′ = x, J(0) = 0 on each reference substep and the constant
coordinate 1 for the feed. One primitive per species and cell suffices.
For constant conductance k and volume V, the net integral on face i → j
is k(J_i − J_j)/V. Similarly a first-order gross channel is its rate
coefficient times J_i. Exact source integration uses b times duration.
No inversion of a rank-deficient endpoint balance is required.

At substep length h take the exponential action on this augmented
matrix using the [same Taylor implementation](../../../../experiments/vitriol/field_bound.py).
All center inputs are exact binary64 rationals, including each recentered
state. For the first omitted term v at degree d+1 and scaled matrix H,
the infinity norm of every successive term is at most the preceding
one times r = ‖H‖∞/(d+2). When r < 1 use ‖v‖∞/(1−r) as a simultaneous
per-coordinate tail bound ε. A zero omitted vector implies exact termination.
Compute in the declared mol, s coordinates. Numerical scaling is fixed.
For n physical coordinates and incoming joint state error E in 1-norm,
the new state radius is at most E + nε + recentering distance. The
primitive error **increment** is at most hE + nε, by integrating the
homogeneous difference and using the contraction above. Sum primitive
centers exactly within one gap. Round both radii upward. Reset J at each
reference substep and the accumulated integral at each sample gap, while
carrying the state radius across all stage boundaries.

Multiplying the joint primitive radius by k/V suffices for a face since
|e_i−e_j| ≤ ‖e‖₁. Round binary64 endpoints outward and intersect each
one-way channel with its known half-line. Recheck every cell-species
balance using exact sums of the serialized intervals. This is a necessary
compatibility check. The joint witness is the unique affine solution
bounded above, not arbitrary independent points chosen from each interval.
Exhausted Taylor, subdivision, reference-radius or sparse-product budgets
return INCOMPLETE_REFERENCE with zero steps. Invalid inputs and inconsistent
balances raise instead.

## Checks and costs

[Python 3.12](integrals-combined.txt) passed 94 tests across the channel
and field files. [Python 3.10](integrals310.txt) passed the 14 new tests.
Scalar decimal controls and an independently assembled per-channel DOP853
solve are included. The latter is a numerical check, with the stated
1e-12 mol allowance, and shares the declared model.

[Shared-host observations](integrals-probe.txt) include first and later
calls in the same process. The default 12-cell example used 23,168 logical
products in both direct rational and sparse reference computations. Both
returned the same bytes. Warm median times for this part were 1.284 and
0.216 seconds respectively. Replaying the full Strang case and computing
the certificate together took a warm median 2.718 seconds. The process
peak of 96,232 KiB at the direct comparison includes prior solves and
imports. The stiff probe spent 1,499,980 products and returned no history.
The measurements concern these inputs on a busy host with one BLAS thread.
No portable latency or tail guarantee. The driver now binds loop variables
explicitly for lint. The recorded calls were synchronous.

```sh
python -m pytest -q experiments/sandbox_foundation/tests/test_vii_integrals.py experiments/sandbox_foundation/tests/test_vii_field*.py
python -m docs.research.vitriol.integrals.probe
```
