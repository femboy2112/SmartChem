# Dissolved oxygen follow-up screen

**EMP remains UNVERIFIED.** This is public-source reconnaissance and a
test of provenance, with no preregistration, model run, fit or holdout
score. The reviewer saw published measurements and the authors'
comparison in Helm Table 8. Record that exposure before any further use.
The historical tier W record is unaffected.

## Strongest lead

Helm, Jalukse and Leito (2013), [Report on method for improved,
gravimetric Winkler titration](https://doi.org/10.25607/OBP-1231),
University of Tartu, is a primary measurement report. Page 36 identifies
the underlying [2012 paper](https://doi.org/10.1016/j.aca.2012.06.049).
Treat them as a single source family.

* Sections 2.2.2, 3.8 and 4.1, Table 8 (pp. 29–30) document aerated
  MilliQ water, seven parallel determinations per set, date, measured
  temperature in °C and total atmospheric pressure in Pa. Of 14 sets,
  the first two on 15 March 2012 contain KCl. Columns 3–14 span
  12 distinct dates in 2011–12 at nominal temperatures from 5 to
  30 °C. Seven analyses within a set do not establish seven independent
  equilibrations. The pooled repeatability estimate in §3.8 includes
  the salt sets.
* Only the direct gravimetric Winkler row (oxygen subscript GW) and its
  own expanded uncertainty in mg/dm³, coverage factor 2 (footnote a),
  are candidates. Separate reference, pressure-normalized, difference
  and proficiency-score rows are unsuitable targets. Do not divide an
  uncertainty for a reported mean by the square root of seven.
* Sections 2.2.2–4 and 3.7 give thermometer uncertainty ±0.02 °C
  (k = 2), pressure standard uncertainty 5.2 Pa, inlet air source,
  minimum 95% relative humidity and RH measurement uncertainty ±5%
  (k = 2). Section 2.2.4 assigns standard uncertainty 41 Pa to a
  CO₂ correction and 0.017 mg/dm³ to potential departure from saturation.
  These belong to a boundary or reference budget. They must not be
  blindly added to the analytical budget or copied as independent
  random errors. Table 8 lacks per-set measured oxygen partial pressure,
  dry oxygen fraction and humidity. A defensible future comparison needs
  a justified dry air composition and wet-gas correction with propagated
  uncertainty. Never derive the boundary by inverting the reference
  concentration.

### Checks for circularity

The direct result in §2.4, Eq. 15 (p. 21), uses mass ratios, titrant
standardization, gas-saturated water density (§2.2.1, Eq. 1, Watanabe
and Iizuka, Ref. 21), volatilization and parasitic-oxygen corrections.
The latter include an atmospheric-pressure adjustment. Section 2.3.5
and Table 3 estimate a reagent correction from empirical slopes. Two
regressions were omitted for slope relative standard deviation above
20%. No further disagreement was found in the reported Grubbs check.
The Table 3 comparison of intercepts to ISO values is separate.
Section 3.8 states that no parallel trueness results were rejected.

The report explicitly uses Benson and Krause via ISO 5814 for the
freshwater saturation comparator (§§2.2.3–4 and 3.8, Refs. 13–15).
That comparator informs validation, including En. I found no explicit
use of its predicted solubility in Eq. 15, the correction-slope rejection
rule or selection of parallel trueness results. This is a reading of the
report. The expected titrant amount used for pre-titration (§§2.3.4 and 2.3.7)
has an unspecified basis. Possible method-development bias merits further audit. The two
calculation workbooks listed in §7 are absent from the downloaded
repository PDF (`pdfdetach -list` showed zero attachments). The report
and its comparison were public before this search. The
[DataCite record](https://api.datacite.org/dois/10.25607/obp-1231)
had an empty `rightsList`. I found no explicit redistribution licence
in the repository item metadata. No external document, worksheet or
measurement table is distributed here.

## Model ancestry

* SmartChem at `b4209dd4e2e71fa907e9037be2da56263d3ff11c`,
  `experiments/sandbox_foundation/temperature_law_xxv.py:393–400`,
  transcribes a database oxygen law. Under
  `benchmarks/solid_equilibrium_xxiii/db/`, `phreeqc.dat:1140–1143`
  and `wateq4f_PWN.dat:3583–3589` agree. The latter credits
  `llnl.dat` in August 2005. See `science/expected_hashes.json`.
  The date suggests the law predates Helm's measurements. Neither
  its primary fit family nor a measured uncertainty follows from that
  comment. Its 273.15–373.15 K interval is a module assertion.
* [Bok, Moog and Brendler (2023)](https://doi.org/10.3389/fnuen.2023.1158109),
  §§2–3, 4.1, Eqs. 7–8, Table 2, give a distinct candidate model.
  Their water fit uses the IUPAC collections of Battino et al. (1981)
  and [Clever et al. (2014)](https://doi.org/10.1063/1.4883876) over
  273.15–373.15 K at a stated oxygen partial pressure of 101.325 kPa.
  The [supplement](https://doi.org/10.3389/fnuen.2023.1158109.s001)
  first table has 419 labelled cells and 31 distinct literal source
  labels, the latest labelled year 2003. Those counts include compiled
  recalculations and repeated family names. No Helm label occurs.
  Benson et al. 1976 and 1979 do occur. The separate Benson and Krause
  comparator is consequently a poor independence check. The
  [corrigendum](https://doi.org/10.3389/fnuen.2023.1292254) addresses
  Tables 5 and 9. The article and supplement are CC BY.
  The fit uses fugacity, molality and an activity coefficient.
  Verify standards, log conventions, pressure conversion, density,
  parameter covariance and low-partial-pressure applicability before
  using it with SmartChem's ideal fixed-pressure boundary. It is a
  lead for a separately audited model. No substitute law was installed.
* [IAPWS G7-04](https://iapws.org/technical-guidance/release/HenGuide.download),
  pp. 5–6, explicitly cautions against using its broad-temperature
  correlations for low-temperature-only work. Table 5 reports fits
  above 333.15 K. It cannot supply a room-temperature uncertainty.
  IAPWS permits publication with attribution (p. 1).

## Independent archive check

[Hahn and Körtzinger (2025)](https://doi.org/10.3389/fmars.2025.1589920),
§2.3.1, [supplement](https://doi.org/10.3389/fmars.2025.1589920.s001)
Tables S3–S4 and [PANGAEA 978166](https://doi.org/10.1594/PANGAEA.978166)
provide a separate source family. The paper and supplement use CC BY
and the archive is CC BY 4.0. Seven of nine calibration CSVs expose
Winkler means and standard deviations. The method allows reduction
from triplicate to duplicate under its outlier criterion. The air
saturation points use municipal water with salinity estimated from
supplier data. The pressure-like fields in those seven headers are
optode channels. They do not establish an independent gas-side
pressure or humidity for those points. Exclude this archive from a
pure-water fixed-boundary test on present evidence.

## Reproduction and next discriminator

Use Python 3.10+ and Poppler. The [pins](oxygen-sources.json) give
direct URLs and SHA-256 values. The [probe](screen_oxygen.py) checks
bytes, table structure and source labels. It does not produce oxygen
predictions, comparisons or empirical verdicts.

```sh
cache=$(mktemp -d)
python screen_oxygen.py "$cache" --fetch > "$cache/structure.json"
cmp oxygen-structure.json "$cache/structure.json"
python screen_oxygen.py "$cache" > "$cache/offline.json"
cmp oxygen-structure.json "$cache/offline.json"
```

I verified the eight inputs twice, including a fresh fetch, with
CPython 3.12.14 and Poppler 25.03.0. The [structure receipts](oxygen-structure.json)
matched. A substituted Helm input was rejected for hash mismatch.
These checks establish metadata and document consistency only.

Next recover the original worksheets and independent gas records,
audit density and bias corrections, confirm reuse rights and decide
whether the boundary is identifiable at a predeclared tolerance.
Keep Helm as exposed exploratory evidence. A prospective test needs
a distinct, still-unseen accession with independently documented
replicates, humidity and oxygen composition or directly measured
partial pressure. Freeze eligibility, model, controls, source groups,
boundary and uncertainty treatment, decision rule and exclusions in
a prior commit before opening outcome columns. A new split of the
already viewed table cannot restore blindness.
