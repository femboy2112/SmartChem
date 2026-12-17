# ThermoML structural audit

**EMP remains UNVERIFIED, 17 December 2026.** The
[NIST ThermoML/Data Archive](https://doi.org/10.18434/mds2-2422)
provides a way to locate primary papers and test what information
the deposited records actually carry. The archive alone cannot
establish qualifying repetition counts for this screen.

## What the archive contains

* [Manifest](https://data.nist.gov/od/id/mds2-2422), version 1.2.6,
  [NIST terms](https://www.nist.gov/open/license). The 189,433,115-byte
  archive has 11,923 matching JSON/XML filename pairs. Count each
  publication once. No member in either format contains the literal
  field name `nRepetitions`. The accompanying
  [schema](https://data.nist.gov/od/ds/mds2-2422/ThermoML.xsd)
  (SHA-256 `5c9945ce07c2a0c4d7bd249ba4d1f76b4a37eba0b872f1f1f6656b4df247ab89`)
  defines that integer under `PropRepeatability` at lines 2433–2438.
  Original publications may report repeats elsewhere.
* [Selector](thermoml.py) uses exact standard InChIKey strings for
  water and 12 candidate partners. Across 4,690 JSON water-key hits,
  891 also contain a partner key. Requiring a two-component
  `PureOrMixtureData` block with both registry IDs resolved gives 308
  property declarations in 208 documents. Other properties, reactions,
  ternaries and alternate identity encodings outside this selector
  cannot be assessed from these counts. The block identifies the
  recorded components. It does not prove solid hydration state, trace
  purity or even which component a concentration refers to.
* 6,234 of 6,244 property slots have a `CombinedUncertainty` key.
  In 305 declarations `sCombUncertEvaluator` says “Data file compiler”.
  The other three have no identified evaluator. A compiler annotation
  cannot be assumed to be the authors' measurement budget. A slot is
  one property location, possibly an average or a derived quantity.
  Neither slot count nor duplicate serialization establishes replication.
* [Receipt](thermoml.json) includes selected document/block/property
  coordinates. SHA-256 covers both the source archive and, separately,
  the sorted inventory of document stem, block ID, property ID, partner,
  name, slot count, slots with combined uncertainty, evaluator and
  phase. Independently parsed XML and JSON inventories must agree as
  multisets. This tests the extraction logic against a second encoding
  of the same source. It adds no independent measurements.

## Two leads for primary-method review

1. [Sun, Wang and Yu](https://doi.org/10.1021/acs.jced.5b00005),
   block 9, property 1, gypsum and water, has seven liquid molality
   slots. Obtain methods and sample records for phase persistence,
   temperature, analytical totals versus free ions, density and
   standard-state conversion, replicates and uncertainty. Review the
   primary origin of each model constant and overlap with compilations
   before considering an independent holdout.
2. [Chapoy et al.](https://doi.org/10.1021/je049869d), block 1,
   property 1, nitrogen and water, has 52 liquid mole-fraction slots.
   [Mohammadi et al.](https://doi.org/10.1021/je049676q) has the same
   four authors and 35 gas-phase slots. Keep them in one family.
   Check solute identity, measured partial pressure, gas composition,
   pressure regime, fugacity convention and gas–liquid equilibrium.
   A gas-phase fraction cannot substitute for a dissolved concentration.

OpenAlex and Semantic Scholar identified no open full PDF for Sun or
Chapoy in this search. Figshare resource DOI lookups returned empty
lists for both. Further accessible calcium sulfate supplements did not
resolve these gaps. [10.1021/acs.jced.5b00454.s001](https://doi.org/10.1021/acs.jced.5b00454.s001)
Figs. S1–S3 describe predictions, [8b00385 SI](https://doi.org/10.1021/acs.jced.8b00385.s001)
Table S1 concerns a quaternary system, and [9b00354 SI](https://doi.org/10.1021/acs.jced.9b00354.s001)
identifies a 35 °C study outside the 25 °C activity law.

No measured values were displayed, scored or used to select records in
this archive audit. Search metadata, field names, method labels and
source identities were visible. Obtain separate primary evidence,
adjudicate eligibility and contamination, then freeze the full
preregistration before evaluating any outcomes.

## Offline verification

Python 3.12.14, standard library only. Download once to a private cache.
The reader checks the published digest before parsing, streams members
without unpacking to disk and inspects only structural fields.
[Controls](thermoml-controls.txt) also exercise unknown source bytes,
numeric payload changes, missing uncertainty, identity and arity.

```sh
cache=$(mktemp -d)
curl --fail --location --proto '=https' --output "$cache/ThermoML.tgz" \
  https://data.nist.gov/od/ds/mds2-2422/ThermoML.v2020-09-30.tgz
python3 thermoml.py "$cache/ThermoML.tgz" > "$cache/thermoml.json"
cmp thermoml.json "$cache/thermoml.json"
python3 -B check_thermoml.py > "$cache/controls.txt"
cmp thermoml-controls.txt "$cache/controls.txt"
```
