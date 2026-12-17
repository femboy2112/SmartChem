# Dissolved oxygen at equilibrium with ordinary wet air

This source-only calculation uses atmospheric equilibrium in pure water.
It asks how an interval of temperature and pressure values changes the
predicted concentration. It assumes zero salinity, ordinary air and
saturation with water vapor at water temperature. It has no gas-handling
instructions, time evolution or apparatus interface. The result cannot
be used for an unspecified atmosphere, brine, or disequilibrium.

Run this from a source checkout with a supported Python version.
The example's two closed intervals describe a synthetic rectangle.

```bash
python -m experiments.sandbox_foundation.air_saturation --temperature-C 1.15 11.7 --pressure-atm 0.5 1.062
```

[Example](example.json) gives about **5.35–15.04 mg/L**. The extra digits
in the machine receipt preserve the numerical enclosure. They specify no
measurement precision. The input bounds propagate through one published
correlation. Uncertainty in the correlation and departures from its gas
and liquid assumptions are separate and unquantified. These oxygen units
differ from the molar units in the generic kinetic boundary. This calculation
does not install or infer a rate or a Henry constant.

The Python module exposes `evaluate(request)` and `verify(request, record)`.
Use the example's `input` object with two decimal strings per interval, in
ascending order, at most three whole and twelve fractional digits. Equal
endpoints give a point query. Supply the expected inputs separately to
verify. The source pin identifies the local implementation. The published
PDF pin is a transcribed source coordinate, checked separately. Replay
assumes trusted local code and cannot authenticate an author's identity.

## Why these two corners suffice

See the [equations and provenance](SOURCE.md). Denote temperature in °C by
t, absolute temperature by T, pressure in atm by P, water vapor pressure by
u, and the virial term by θ. All arguments below use the decimal constants
as printed. Over 0 ≤ t ≤ 40 and 0.5 ≤ P ≤ 1.1 we have 0 < θ < 0.001 and
−0.000015 < θ′ < 0 directly from its quadratic. The vapor exponent increases.
At the upper endpoint it is less than −2.6. The positive Taylor sum for
exp(2.6) through degree 8 exceeds 12.5. Thus 0 < u < 0.08. The derivative
u′ = u(3840.70/T² + 433922/T³) is between zero and 0.006 per kelvin.

For fixed T the sign of the pressure derivative is the sign of
1 − θ(2P − u), which is positive. For the temperature derivative of
the log concentration, split the baseline from the pressure correction.
Multiplying the baseline log derivative by T⁵ gives

```
N(T) = −157570.1 T³ + 132846160 T² − 37314000000 T + 3448779600000.
```

Write a = 273.15, b = 313.15. On this interval the cubic is a convex
combination of its four Bernstein coefficients N(a), N(a) + 40 N′(a)/3,
N(b) − 40 N′(b)/3, N(b). The largest divided by b⁵ is less than −0.013.
Consequently N(T)/T⁵ < −0.013 everywhere. The remaining log derivative is

```
(P − 1) [ u′ / ((1 − u)(P − u)) − θ′ / ((1 − θ)(1 − θP)) ].
```

This is nonpositive below unit pressure. Above unit pressure it is less
than 0.1 (0.006 / 0.92² + 0.000015 / 0.99) < 0.001. The sum is strictly
negative. Evaluate the warm, low-pressure corner for the lower bound and
the cold, high-pressure corner for the upper bound. The rational inequalities
are exercised in `test_pressure_and_temperature_order`.

Polynomial evaluation and multiplication use exact fractions. For each
exponential, round the rational argument down and up at 72 decimal digits.
Python's [Decimal.exp](https://docs.python.org/3/library/decimal.html#decimal.Decimal.exp)
is correctly rounded half-even. Step each value one representable number
outward. The pressure factor is monotone in u at fixed T and P, with
derivative sign P − 1, so both end factors enclose it. Finally direct the
decimal string endpoints outward at 36 fractional places. This argument
assumes the documented Python arithmetic semantics.

## Results and exclusions

[Scope](SCOPE.md) at `936897dd5378219397c8f670a380b1675a5deb06`.
The synthetic grid was assigned to a second implementation before the
in-tree comparison. [Reference values](reference.json) and discriminator
at `831c659c2375d8f4a8e3e163ff2f5548e9e20d72`. The test module could
not import the missing implementation at this point. Code at
`1171d087d4589ee4d76a0c25de4377ef7926bb45` includes two additional
controls for the CLI and omitted vapor pressure. All 30 reference numbers
lay in their point enclosures of width at most 1e-30 mg/L. The [3.12](air312.txt)
and [3.10](air310.txt) runs each passed all 63 tests without skips, including
the existing gas and temperature suites. Reproduce as follows.

```bash
s=experiments/sandbox_foundation/tests
python -m pytest -q -rs "$s/test_air_saturation.py" "$s/test_xxv_gas_boundary.py" "$s/test_xxv_temperature_law.py"
cd docs/research/vitriol/air
python decimal_check.py
# Only this last reference uses the optional mpmath 1.3.0.
python reference.py > /tmp/smartchem-air-reference.json
cmp reference.json /tmp/smartchem-air-reference.json
```

All three numerical implementations use the same physical equation.
[Measurement screening](../empirical/oxygen/OXYGEN.md) found an exposed
study with repeat information. Its authors' comparison uses this source
family. It supplies no independent verdict here. Model predictions for
the measured conditions were never computed in this exercise. The
registry and preregistrations are unchanged.
