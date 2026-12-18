# Liquid tracer transport screening, 2026-12-18

**EMP remains unverified.** Baseline `ef9f70549f8073bb01721f0f87308f5e2ebf5212`.
The [independent measurement gate](../../../OPERATION_VITRIOL_2_0.md#4-independent-measurement-campaign-critical-path)
still applies. This is a methods screen and synthetic software check.
No preregistration, fitted parameter, held-out score or physical validation.
Record prior exposure to the metadata, methods, headings and descriptions
of repeat conditions below before considering any future cohort.

Discovery included Crossref, DataCite, OpenAIRE and Europe PMC, with queries
including `"two tanks" AND "mixing"`, `"diffusion coefficient" AND "liquid" AND "measurement"`,
`aqueous diffusion interferometry` and `"diffusion" AND "saccharides"`.
Some DataCite requests timed out and Crossref and OpenAlex returned HTTP 429.
No new two-vessel source established known initial stocks, fixed volumes,
independently known balanced flows, mixing, sampling losses, replicate
membership and uncertainty together in this search. The four diffusion
leads below are distinct publications. Independence of calibration, raw
measurements and coefficient sources remains unverified.

## Primary methods and blockers

* [Hamada and de Anna](https://doi.org/10.1007/s11242-021-01704-0),
  PMC9849178.1 (CC BY 4.0), JATS Sec4–6, Sec8–9, Sec13 heading.
  A pressure stop precedes transverse diffusion with reflecting walls.
  The nominal dye feed is 0.15 mg/L in 80% MilliQ water and 20% glycerol
  against blank solvent. Sec4 names “methyl blue dye” and the heading
  says “Methylene Blue Dye”. Resolve identity, molar mass and charge
  from provenance before assigning a species. The polystyrene particles
  are a separate tracer. The 293 K Stokes–Einstein estimate for particles
  cannot supply the dye mobility. The initial profile can be selected at
  an arbitrary start time. Sec9 determines D by minimizing squared error
  for individual profiles. Across-time variation of the estimates does
  not establish independent replicate uncertainty. Reusing these estimates
  to predict those profiles would leak the response. Changes of camera
  or flow conditions do not establish a keyed replicate set.
  A future screen needs independent D at matched temperature and matrix,
  run IDs, predeclared initial frames, clock and optical calibration with
  uncertainty, residual-flow and wall-loss controls, and separate test runs.
  The 40 × 1 × 0.08 mm chamber holds **3.2 µL total**. Even the entire
  chamber falls below the 0.1 L per-cell admission minimum in
  `experiments/vitriol/field.py:153–200`. That interface fixes temperature
  and synthetic species. Never enlarge the experiment to force admission.
* [V. S. Atwal, UBC](https://doi.org/10.14288/1.0059032).
  DataCite description only, zero-field profiles including glucose and
  sucrose. The [item](https://open.library.ubc.ca/cIRcle/collections/ubctheses/831/items/1.0059032)
  and [PDF endpoint](https://open.library.ubc.ca/media/download/pdf/831/1.0059032/1)
  returned verification HTML and the [handle](https://circle.ubc.ca/handle/2429/30560)
  requested a CAPTCHA. No reuse rights inferred. **Next discriminator** is
  an accessible methods and data appendix for zero-field neutral solute
  runs. Check dilution, constant-D regime, temperature, dimensions,
  initial profiles and boundary conditions, replicate IDs, uncertainty,
  independent calibration and provenance before considering registration.
  Freeze the model, runner, data hashes, controls, interpretation and
  thresholds in the existing registry with checked Git ancestry before
  any held-out comparison.
* [Ju, Jo and Kim](https://arxiv.org/abs/1709.01595v1), §4 PDF p. 11.
  Optical refractometry at 25 °C, 40 × 40 × 16 mm cuvette, distilled
  water and a 30% salt solution. Neither dilute neutral-tracer behavior
  nor an unambiguous solute, concentration basis, independent repeats
  and measurement uncertainty are established. No redistribution assumed.
* [Meng et al.](https://doi.org/10.1038/s41598-018-30650-z),
  PMC6105602.1 (CC BY 4.0), JATS Sec4. A one-dimensional error-function
  model of mutual water-isotope diffusion uses a lens observable.
  Matching this to finite reflecting walls requires a boundary-error
  analysis, independent D and an optical observation model. No eligible
  raw histories with replicate uncertainty established here.

## Independent software controls

`experiments/sandbox_foundation/reactive_grid_xxv.py:109–141,191–251`
admits a neutral research strip with conductance 1000 DA/dx L/s and cell
volume 1000 A dx L in SI geometry. D is assumed. For N cells take the
mode cos(π(i+½)/N). Its reflected ghost values equal the adjacent end
values, so the centered second difference multiplies the mode by
−4 sin²(π/(2N)). Its amplitude therefore decays at rate
4D sin²(π/(2N))/dx². This tests the discrete model only.
For balanced two-way exchange in
`experiments/sandbox_foundation/general_coupled.py`, subtracting the
two volume-normalized balances gives exponential decay of the
concentration difference at rate Q(1/Va + 1/Vb). Total moles determine
the remaining constant mode.

`contract.py` tests 35 cell-time pairs and nine unequal-volume vessel
samples using synthetic inputs. Amount error stays below 1e−11 mol and
total drift below 1e−13 mol for these fixtures. Dropping the return
stream or dividing the strip decay rate by 1000 changes at least one
sample by more than 1e−5 mol. Charge, inconsistent research geometry
and inadmissible public volume must be refused.

## Replay from the repository root

For this replay use [the integrated source tree](https://github.com/femboy2112/SmartChem/tree/ed44dd7819df5304fc27f4a4123b1d17bfbc43f0).
The synthetic control imports the experimental field and geometry modules
from the preview. This ledger branch carries their receipt and replication
script, while the executable solver is reviewed separately.

The regression receipt used Python 3.12.14, pytest 9.2.0, NumPy 2.5.5
and SciPy 1.18.1. The methods check used Poppler `pdftotext` 25.03.0. Only pinned metadata, hashes and receipts are archived.
The opt-in fetch stores third-party files locally. Omit `--fetch` for
offline replay. Changed bytes (including mutable DataCite metadata)
require renewed inspection. The probe checks four one-byte append
mutants and selected method anchors. Human eligibility judgments remain
separate.

```sh
set -eu
D=docs/research/vitriol/empirical/transport
export PYTHONPATH=. OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
mkdir -p build
python -B "$D/screen.py" --fetch build/tracer-pins > build/screen.json
cmp "$D/screen.json" build/screen.json
python -B "$D/contract.py" > build/contract.json
cmp "$D/contract.json" build/contract.json
python -B -m pytest -q -p no:cacheprovider \
  experiments/sandbox_foundation/tests/test_xxv_reactive_grid.py \
  experiments/sandbox_foundation/tests/test_vii_geometry.py \
  experiments/sandbox_foundation/tests/test_xxi_s5_bulk_exchange.py
```
