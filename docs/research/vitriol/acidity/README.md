# Nonlinear pH checks for closed, bulk-mixed acetate fields

The [certificate](../../../../experiments/vitriol/aqueous_certificate.py) checks **both activity pH and concentration pH** at every cell, macrostep and switch face. The [instrument](../../../../experiments/vitriol/instrument.py) still computes the experiment. This optional check recomputes the record against the caller's specification. It returns two independently scoped dispositions.

| Output | Exact comparison problem | Decision |
| --- | --- | --- |
| conditional | Reported A and B amounts divided by the cell volume, all read as exact represented values | Require at most \(10^{-8}\) pH units of error in each quantity |
| propagated | Exact unsplit finite-volume transport of A and B at the declared sample times, followed by the same local equilibrium | Report the numerical bound actually obtained. No prescribed accuracy verdict |

Only ENCLOSED carries a bound. INCOMPLETE_REFERENCE carries a reason, no partial history and no maximum. An unavailable transport proof need not invalidate the conditional check. Invalid or altered experiments are refused. Matching replay checks reproducibility under caller-selected inputs in a trusted build. A content hash makes no claim about authorship.

## Reproduce the check

Run in a source checkout with the development dependencies.

```python
from experiments.vitriol import aqueous_certificate, instrument

spec = {**instrument.aqueous_example(), "model": "acetate-davies"}
record = instrument.run(spec)
proof = aqueous_certificate.certificate(spec, record)
assert aqueous_certificate.verify_certificate(spec, record, proof)
for lane in ("conditional", "propagated"):
    print(lane, proof[lane]["status"], proof[lane]["max_error_pH"])
```

## Scope and objections

Only the sealed, isothermal 298.15 K fields with equal bulk exchange, neutral transported totals, implicit solvent and instantaneous local equilibrium are admitted. A denotes total acetate in mol/L, B denotes total inorganic carbon in mol/L, and sodium concentration is identically B. Water is an implicit reservoir. The carbonic acid convention lumps dissolved carbon dioxide and hydrated carbonic acid. Both pH values use a 1 mol/L standard state. The Davies law uses the instrument's molarity approximation. Concentrations follow the instrument's dilute limit of 0.025 M per component, with its separate \(10^{-14}\) M numerical slack at sampled totals.

The constants are the represented values in [aqueous_equilibrium.py](../../../../experiments/sandbox_foundation/aqueous_equilibrium.py#L250-L278) and [carbonate_equilibrium.py](../../../../experiments/sandbox_foundation/carbonate_equilibrium.py#L132-L149). The [mixed projection](../../../../experiments/sandbox_foundation/general_equilibrium.py#L315-L397) and the independent checker share these declarations. The checker does not use the solver's root algorithm, polynomial or fitted fixed-point residual to prove coverage. The reported hydrogen and ionic values propose a search rectangle. Their validity must be established separately.

- The [charge route's comment](../../../../experiments/sandbox_foundation/coupled_equilibrium.py#L149) at baseline 2e6a4f4 describes the residual as decreasing. For the implemented cation-minus-anion convention its derivative in hydrogen concentration is positive. Bracketing still works. The proof below uses the actual sign.
- A small charge residual does not establish a pH tolerance. In ideal pure water \(h=1.0001\cdot10^{-7}\) M gives a residual below \(10^{-10}\) M while the pH difference from 7 exceeds \(10^{-8}\). A label swap can leave all species unchanged. A monovalent correction applied to divalent carbonate changes the bicarbonate control by more than \(10^{-4}\) pH units.
- This proof does not cover physical pH accuracy, parameter uncertainty, activity-law discrepancy, finite-rate chemistry, solvent inventory, diffusion of separate charged species, spatial truncation, grain behavior, unobserved times, species concentration error or arbitrary nonlinear networks.

## Proof of local separation

Write \(h=[\mathrm{H}^+]>0\), \(g=\gamma_1>0\), \(u=g^{-2}\). Davies uses \(\gamma_2=g^4\), while the ideal model uses \(g=1\). Set

\[
x=K_1u/h,\quad z=K_1K_2u^3/h^2,\quad
m=(x+2z)/(1+x+z),\quad f=z/(1+x+z).
\]

The charge residual is

\[
Q(h,g,A,B)=h-K_wu/h-AK_a u/(h+K_a u)+B(1-m).
\]

The positive carbonate partition weights for charges \(q=(0,1,2)\) are \(1,x,z\). Increasing \(\log h\) lowers the mean \(m\) by the charge variance per unit increase. Increasing \(\log u\) raises it by the covariance of charge with \(j=(0,1,3)\), the exponents of \(u\). Hence Q increases strictly with h and increases with g. For fixed g the limits at zero and infinity have opposite signs, giving exactly one positive charge root. Q decreases with A and is affine in B with either sign of the slope. Test both endpoints of B, keeping sodium tied to that same value of B.

For a proposed rectangle \([h_l,h_r]\times[I_l,I_r]\), enclose \(g(I)\) in \([g_l,g_r]\). Require \(Q(h_l,g_r,A_l,B)<0\) and \(Q(h_r,g_l,A_r,B)>0\) at both B endpoints. This encloses the unique continuous charge root for every ionic strength and every pair of component totals in the given box.

At a charge root the definition \(I=\frac12\sum c_i q_i^2\) reduces to \(I=h+B+Bf\). The fraction f decreases with both h and g, as seen by dividing all weights by z. Require

\[
I_l < h_l+B_l(1+f(h_r,g_r))\quad\text{and}\quad
h_r+B_r(1+f(h_l,g_l))<I_r.
\]

The ionic map thus sends the closed interval strictly inside itself, proving existence by continuity. Using any h in the box for the two terms separately loses sharpness but preserves the inequality.

### Uniqueness over the admitted ionic domain

Let \(t=\log u\), \(w=K_wu/h\), \(\alpha=K_au/(h+K_au)\). Implicit differentiation of Q on the charge root gives

\[
\lambda=\frac{d\log h}{dt}=
\frac{w+A\alpha(1-\alpha)+B\,\operatorname{Cov}(q,j)}
{h+w+A\alpha(1-\alpha)+B\,\operatorname{Var}(q)}.
\]

Every pairwise slope \(\Delta j/\Delta q\) lies in [1,2]. The pairwise covariance formula therefore yields \(0\le\lambda\le2\). Also \(d\log f/dt=3-E[j]-\lambda(2-E[q])\) lies in [−1,3] since \(2q-j\ge0\). For \(J=h+B+Bf\), positivity gives \(|d\log J/dt|\le3\), including B=0.

For the Davies coefficient \(D=0.509\), \(\beta=0.3\) as represented and \(r=\sqrt I\),

\[
\frac{dt}{d\log I}=2D\ln(10)\left[\frac{r}{2(1+r)^2}-\beta I\right].
\]

The square bracket has magnitude at most \(1/8\) for \(0<I\le1/2\). Its first term is at most \(1/8\) by \((1+r)^2\ge4r\). Below \(I=1/4\) the subtracted term is at most 0.075. Above that point the first term is at least \(1/16\) and the second at most 0.15. Thus the log-space Lipschitz constant of J is bounded by \(6D\ln(10)/8<22/25<1\), checked with an upper enclosure for the logarithm. Two distinct fixed points are impossible. For the ideal law J is constant in I. This argument proves uniqueness on the specified domain, independently of convergence of the production iteration.

### Arithmetic, transport and refusal

Rational arithmetic covers all signs, comparisons and inventory conversions. An integer square root gives a lower dyadic approximation within \(2^{-160}\). Compute the two pieces of the Davies exponent separately, allowing nonmonotonicity. For the increasing transcendental functions ln, exp and log10 use the Python [decimal correctly rounded operations](https://docs.python.org/3/library/decimal.html#decimal.Decimal.exp) at precision 48, taking one adjacent decimal outward after rational conversion and again after function evaluation. The proof depends on those rounding guarantees. Apply decreasing negative log10 to the h interval and the positive product \(gh\) interval. The larger distance from each reported value to the two endpoints bounds its absolute error. Float displays round upward. The receipt binds the exact per-cell rectangles in order by digest and retains both per-cell error arrays.

For the propagated lane use the [field action](../trajectory/field.md) on the sealed projected specification after full aqueous replay. At each frame enlarge the recorded A and B amounts separately by the certified maximum state error. Intersect each interval with zero through its component's maximum initial amount. Each closed equal-volume exchange generator is Metzler with row sums zero. Its exponential is nonnegative and row stochastic, so the maximum principle persists under every switch. Divide by V exactly. Enclose the equilibrium uniformly over this larger box with sodium equal to total carbon. The demonstration's ideal and Davies projection do not feed back into transport. This separation is essential.

Use a relative half-width \(10^{-9}\) on h and twice that on I. The propagated check can expand both by successive factors of ten through \(10^7\). Unresolved signs, domain failures, missing transport references or the conditional tolerance gate fail the relevant comparison without truncation.

## Evidence

The [registration](preregister.md) at 8e93723 and [missing module](baseline.txt) at 3cedc4f preceded implementation ea31a35. Additional controls at 7534694 preceded [actual solver challenges](../../../../experiments/sandbox_foundation/tests/test_vii_acidity.py) and [example runner](probe.py) at 96eddec3ab96b643319d4d42cc459655e7bdcdee. The [raw examples](observed.json) contain the input specifications, source and model identities, runtime, per-cell numerical bounds and elapsed times. The [test logs](regressions.txt) are local. Changes to the integrated kernel can change the replay pins.

| 4 × 3 demonstration | Conditional maximum, rounded up | Propagated maximum, rounded up |
| --- | ---: | ---: |
| Ideal | 4.343 × 10⁻¹⁰ | 4.343 × 10⁻⁹ |
| Davies | 4.674 × 10⁻¹⁰ | 4.674 × 10⁻⁹ |

Each maximum spans both pH definitions over all 14 frames and 12 cells. Independent 60-digit decimal charge bisection and outer iteration check the boxes. The two-cell diffusion control computes unsplit totals analytically. None of these are physical measurements.

```bash
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
python -m docs.research.vitriol.acidity.probe
PY="$(command -v python)" PYTEST_ARGS="-q -p no:cacheprovider -rs --tb=short" bash scripts/run_suite.sh experiments/sandbox_foundation/tests/{test_vii_acidity.py,test_vii_instrument.py,test_vii_field_bound.py}
ruff check experiments/vitriol/aqueous_certificate.py experiments/sandbox_foundation/tests/test_vii_acidity.py docs/research/vitriol/acidity/probe.py
```
