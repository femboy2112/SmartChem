# V3 independent measurement screen

**EMP remains UNVERIFIED.** At SmartChem
`b4209dd4e2e71fa907e9037be2da56263d3ff11c` the only registered
measurement is Guidone 2025, tier W. The [XXV rules](../../OPERATION_XXV_PREREGISTRATION.md)
remain frozen. None of these eight additional sources warrants a new
qualified registration. No new prediction, proxy calculation, parameter
fit, holdout comparison or change to the holdout registry was made.

## What was checked

Discovery used OpenAlex title and text searches for calcite solubility,
CO₂ pressure, aqueous calcium carbonate, dissolved oxygen and Henry
constants, then publisher, institutional and NIST records. This is a
targeted sample. [The inventory](sources.json) gives precise coordinates,
access conditions, source byte hashes and the reasons for exclusion.
No external PDFs or datasets are redistributed. Licence links for
applicable records are [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)
and [CC BY 3.0](https://creativecommons.org/licenses/by/3.0/).

The intended XXV comparison needs measured equilibrium total calcium,
units convertible to mol/L, independent repeat information and stated
uncertainty, known solid phase, temperature, a maintained gas boundary
with known CO₂ partial pressure and a dilute compatible matrix. The
pressure ceiling comes from `experiments/sandbox_foundation/open_calcite_xxv.py:99–101`.
The gas–liquid alternative needs a traceable Henry law, independently
measured dissolved concentration and gas boundary in that law's domain.
The O₂ law at `temperature_law_xxv.py:393–400` has incomplete primary
provenance. A study in a different domain needs its own reviewed model.

The most deceptive match is Penha's near-atmospheric series. Read
§4.2.1 before using Appendix I. The correction to the measured pressure
uses the Plummer and Busenberg source family itself. The related
[Ferreira et al. 2022 paper](https://doi.org/10.71190/2022-11pdpetro-72827)
also discusses the pressure correction. The
[2025 article](https://doi.org/10.1021/acs.jced.4c00670) has overlapping
authors. Its full text was unavailable in this screen. Its data lineage
requires a separate check.

**Prior exposure.** Screening exposed published measurement values,
uncertainties and some authors' own comparison columns. None of these
rows is blind. Preserve this disclosure if revisiting these families.

## Reproduce the screening evidence

With Python 3.12, curl 8.14.1 and Poppler 25.03.0, from this directory:

```sh
python check_sources.py --fetch > replay.json && cmp screen.json replay.json
```

For offline replay, supply `--local DIRECTORY` in place of `--fetch`.
Use the inventory ID plus `.pdf`, except for `bo-2018.json`.
[The receipt](screen.json) records the byte-mutation control for each
source, text anchor counts and the pressure support of the calcium
block. A changed file or missing anchor stops verification. These checks
locate passages for human review. They cannot prove scientific validity
or source independence.

## Next discriminator

Inspect the 2025 Ferreira source for a separately collected, pure-water
calcite series with raw equilibrium gas pressure, gas composition and
water-vapour correction independent of the tested law, replicate counts
and calcium uncertainties. If the only available pressure is adjusted
against the calibration family, exclude it. If qualified evidence is
found, freeze all applicable rows, units, phase and source exclusions,
uncertainty propagation, metric, controls and verdict before evaluating.
Commit the PENDING registration with the model, runner and data pins,
then run the controls before the holdout, retaining failures.

## Three follow-up reads outside the automated sample

* [Vieira 2019](https://repositorio.ufrn.br/handle/123456789/38729),
  §3.4.2 pp. 43–44 and Table 12, already uses a partial-pressure
  correction fitted to Nakayama, Plummer and Busenberg, and Coto.
  [PDF](https://repositorio.ufrn.br/server/api/core/bitstreams/6a84256d-6e5d-4e7f-84ae-6e4af95d0791/content)
  SHA-256 `79202113204c5d45e371f95a7db76d727aee5bb08673df80a758264577438a71`.
* [Andrade 2018](https://repositorio.ufrn.br/handle/123456789/25495),
  §3.4 pp. 45–46 reports independent reactors and duplicates.
  Table 10 p. 59 gives one selected value and system pressure, without
  row uncertainty or independently measured wet-gas partial pressure.
  [PDF](https://repositorio.ufrn.br/server/api/core/bitstreams/69bd16a4-bc80-4756-ad69-f202e97888b8/content)
  SHA-256 `31a8c96ebcf8a0cd9c6242f97f2faf53b0bd7c6c5c0fd3dabdf15e6ccdec6a1b`.
  Both UFRN documents are publicly accessible. No redistribution assumed.
* [Coto et al. 2012](https://doi.org/10.1016/j.fluid.2012.03.020),
  §2 and Table 2, notes a and b. The authors give calcium and pH
  uncertainties from six repetitions, with three samples per
  temperature described in §2. They give total pressure and adjust CO₂
  to reproduce measured pH in their calculation. That calculation
  cannot supply an independent measured CO₂ boundary.
  [URJC copy](https://burjcdigital.urjc.es/server/api/core/bitstreams/609ccf16-faff-0c23-e053-6f19a8c0ba23/content)
  ([CC BY-NC-ND 3.0 ES](https://creativecommons.org/licenses/by-nc-nd/3.0/es/)),
  SHA-256 `8d5e89447fb7d7246ea1d5a4cb2c2761d6b32c85b2f9b737504dd17204999d1e`.
  Table values and comparisons were visible during screening.

### A separate conditional hypothesis for Coto

A future comparison could ask for total dissolved Ca **conditional on
measured hydrogen activity**. That changes the scientific question.
It cannot qualify the XXV fixed-gas model or validate its gas law.

In the aqueous subset of `open_calcite_xxv.py:3–8`, assume excess pure
calcite, unit water activity, no added charge, molar standard states
and fixed activity coefficients `g1,g2` for monovalent and divalent ions.
Let `h` and `x` denote H⁺ and carbonate activities. Mass action gives
free calcium activity `Kc/x`, bicarbonate activity `hx/K2`, and
CaHCO₃⁺ activity `β Kc h/K2` for association constant `β`.
Electroneutrality multiplied by `x` then requires

```
(2/g2 + h/(K2 g1)) x² + (Kw/h - h - β Kc h/K2) x/g1 - 2 Kc/g2 = 0.
```

Positive constants give one positive root at **fixed** coefficients
because the roots have opposite signs. Add both calcium pairs when
recovering total calcium. This reduction alone gives no uniqueness or
accuracy result for the self-consistent Davies closure. Unmeasured
spectator charge changes the linear term. Before even considering
registration, resolve electrode scale and extrapolation beyond the
reported pH 4 and 7 calibration, uncertainty convention and dependence
across the cooling series, phase identity and unmodelled ions. A first
off-holdout test would compare the eliminated and full speciation
systems with an added-charge mutant. No conditional prediction or
holdout score was computed.

`python check_reduction.py` checks that the polynomial equals minus
`x` times the independently summed signed charge on a dimensionless
rational grid. The neutral fixture stays a root of the unmodified
polynomial when a spectator ion is added, but direct charge balance
then fails. Observed with CPython 3.12.14 on synthetic constants only:

```text
6561 exact rational checks, neutral fixture and spectator mutant passed
```

## Independent local check of the registry guard branch

[Science receipt](verification/receipt.json) and [pytest output](verification/tests.txt)
record the separate source revision `c521e519f4a9a7250e865c438eec35e257d54830`.
The designated set ran 79 tests with four SciPy overflow warnings in
the calcite kinetic-scale check. The holdout-runner and science-status
files ran 58, including the 38 science-status tests. Zero skips in
both sets. Database hashes passed before and after. The empirical lane
remains UNVERIFIED. The receipt excludes full sandbox and production jobs.

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
SC=experiments/sandbox_foundation/science
TESTS=$(python -c "import json; print(' '.join(json.load(open('$SC/manifest.json'))['tests']))")
python -m experiments.sandbox_foundation.science.verify_hashes --report before.json
python -m pytest -p no:cacheprovider -q -rs --junit-xml designated.xml $TESTS
python -m experiments.sandbox_foundation.science.check_junit designated.xml --manifest "$SC/manifest.json"
python -m pytest -p no:cacheprovider -q -rs --junit-xml guard.xml experiments/sandbox_foundation/tests/test_xxv_{holdout_runner,science_status}.py
python -m experiments.sandbox_foundation.science.check_junit guard.xml --expected-executed 38
python -m experiments.sandbox_foundation.science.verify_hashes --report after.json
python -m experiments.sandbox_foundation.science.status_record --run-commit "$(git rev-parse HEAD)" --science-junit designated.xml --hashes-report after.json --out receipt.json
```
