# Freshwater oxygen · methods and authority audit

**EMP remains UNVERIFIED, 17 December 2026.** No prediction, fit,
holdout score, registration or change to the model. Public methods,
metadata and selected headers were inspected. Treat these sources as
previously consulted. The earlier Helm, Hahn and ACT exclusions stand.

## Applicable gate and equation source

The [air scope](https://github.com/femboy2112/SmartChem/blob/0e2a1635f341e573b4dbaa9bacab1119d1bfe3b0/docs/research/vitriol/air/SCOPE.md)
covers liquid water at **zero salinity**, equilibrated with ordinary
air saturated with water vapor. Entire input intervals must lie within
0–40 °C and 0.5–1.1 atm total barometric pressure. The observable is
dissolved O₂ in mg/L. This is a model-only specification. The
[empirical gate](../../../OPERATION_VITRIOL_2_0.md#4-independent-measurement-campaign-critical-path)
also needs independent measured evidence with known conditions,
replication and uncertainties, preregistered before scoring. Keep
Benson–Krause, derivative tables and any instruments calibrated by
them on the same side of a comparison.

The old [memo URL](https://water.usgs.gov/admin/memo/QW/qw11.03.pdf)
now returned an HTML index here. I recovered the original PDF from the
prior campaign cache and verified its frozen SHA-256
`3e1c50979cbaadbf88bf832e7a3e14e30b883a438f0e6f50082fec01254eec12`.
[USGS archive item 2111](https://water.usgs.gov/water-resources/memos/memo.php?id=2111)
now serves a [different PDF](https://water.usgs.gov/water-resources/memos/documents/WQ.2011.03.pdf),
SHA-256 `5945ef22b6b1a708f84f52041253086a0b1437d5a4aebe4b5d72b9f52a21ff5e`.
The prior byte pin remains unchanged.

Using Poppler 25.03.0 with `pdftotext -layout`, the UTF-8 text after
removing whitespace matched on attachment A2 (PDF p. 4, Eq. 1)
and A4 from “The Benson and Krause Equations” through the end of
that page (PDF p. 6, Eqs. 7–11). I checked the coefficient signs,
Kelvin and Celsius arguments, zero salinity factor, nonideal pressure
factor and water vapor term against the [transcription](https://github.com/femboy2112/SmartChem/blob/0e2a1635f341e573b4dbaa9bacab1119d1bfe3b0/docs/research/vitriol/air/SOURCE.md).
Earlier on A4 the extracted text order of the Weiss Eq. 6 differs.
A text digest cannot verify visual equation layout or certify physics.

## Primary leads and exclusions

* [Labasque et al. (2004)](https://doi.org/10.1016/j.marchem.2004.03.004),
  author PDF p. 8, “Precision and accuracy”. Thirty samples came
  from a single tank of distilled water aerated for 12 hours at
  18.8 °C. Analysis spanned ten days. This is useful information on
  precision. Independent equilibrations, a time-linked barometer,
  measured gas composition and water-vapor conditions remain
  unestablished. The PDF specifies Elsevier copyright.
* [Pai, Li and Stephens (2024)](https://doi.org/10.1021/acsomega.4c09084),
  §3.9, CC BY 4.0. The experiment describes six absorbance replicates
  on an air-saturated distilled-water sample. Multiple wavelengths,
  readings and the iodate calibration do not establish independent
  baths. Obtain the equilibrium temperature and pressure history,
  dry gas composition, humidity and sample-linked concentration
  uncertainty. Distinguish reaction and optical measurement
  temperatures from the equilibrium temperature.
* [Smith and Rounds (2024)](https://doi.org/10.5066/P1E6GBRS),
  USGS Oregon experiments 1–2. DataCite metadata describe optical
  monitors, elevation changes, both air-saturated water and
  water-saturated air, and calibration arms tied to USGS DO Tables.
  Saturation checks or in-air records cannot stand in for independent
  liquid measurements. A separate raw assay, matrix, uncertainty and
  time linkage remain unverified. The ScienceBase landing page
  returned HTTP 403 here. No reuse license was listed in this metadata.
* [Näykki et al. (2013)](https://doi.org/10.3390/w5020420), §§2–2.2,
  CC BY 3.0. ESTDO-2012 records MilliQ water and pressure and humidity
  metrology. Its assigned reference concentrations were calculated
  theoretical saturations. Verification by a gravimetric method and
  shared Helm authorship do not supply a separately documented blind
  assay. The publisher HTML is dynamic. SHA-256 of the first retrieval
  was `e4a0e01fbe98b9faa4f93460dad7bf80f7bd49fc3ce2313ac197bf5eb74c8079`.
* [Pensieri et al. (2016)](https://doi.org/10.3390/s16050702), §2.1,
  CC BY 4.0. Five Winkler samples per step were taken from a filtered
  seawater bath. Its salinity excludes this series. The tap-water
  experiments for other sensors do not change the oxygen matrix.
* [Salvetat et al. (2013)](https://doi.org/10.1051/metrology/201310003),
  §§2.2 and 5.1, CC BY 2.0. The freshwater bench regulates oxygen
  and nitrogen by mass flow. A nominal saturation percentage and
  repeated runs do not turn a gas mixture into ordinary wet air.
  [MINKE D9.7](https://doi.org/10.25607/obp-2052) §3.3, PDF p. 16,
  describes a bench with triplicate Winkler samples, temperature
  acquisition and sensor fitting. It shares an author with Salvetat.
  Protocol and fitted sensors cannot establish independent raw runs.
  The report states all rights reserved.

The [NIST repository phrase query](https://data.nist.gov/rmm/records?searchphrase=%22dissolved%20oxygen%22)
returned zero results and [Winkler](https://data.nist.gov/rmm/records?searchphrase=Winkler)
returned one unrelated optics record. These are dated discovery
results. They cannot establish a general absence of NIST evidence.
The [ThermoML screen](THERMOML.md) found one oxygen–water binary
property declaration, [10.1016/j.jct.2008.12.009](https://doi.org/10.1016/j.jct.2008.12.009)
block 1, property 1. Its observable was excess molar enthalpy.
Additional discovery used DataCite (PANGAEA, calibration, Winkler,
barometric pressure), Europe PMC and Ocean Best Practices (MINKE).

**Next discriminator.** Look for archived run logs linked to the
Labasque or Pai methods, or a fresh accession using an independent
assay. Check headers and provenance first for separate equilibrations,
time-matched gas and water conditions, measured oxygen independent of
the model family and a complete uncertainty budget including storage
and shared calibration. Missing critical measurements keep the candidate
out. Any eligible study needs a fresh frozen protocol, controls, data
and runner pins and a strict-ancestor PENDING registration.

## Replay

[Seven pinned sources](freshwater-sources.json), [receipt](freshwater.json)
and [rejection controls](freshwater-controls.txt). No source documents
redistributed. Use the cited terms. Python 3.12.14 and Poppler 25.03.0
were used for a clean fetch and offline replay from this directory.

```sh
cache=$(mktemp -d)
python3 -B freshwater.py --fetch "$cache"
python3 -B check_freshwater.py "$cache" > "$cache/controls.txt"
cmp freshwater-controls.txt "$cache/controls.txt"
```

The default replay checks the current sources and matches the
current-only portion of the receipt. If the frozen original PDF is
available, verify both independently with the additional argument.

```sh
python3 -B freshwater.py "$cache" --historical "$original_pdf" > "$cache/both.json"
cmp freshwater.json "$cache/both.json"
```
