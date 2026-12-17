# Freshwater oxygen follow-up

**EMP remains UNVERIFIED.** This is a methods and metadata screen for
the USGS Benson–Krause formulation in [the air scope](https://github.com/femboy2112/SmartChem/blob/2728f7ec8a24e4e56cb6c8edb9c669c494696346/docs/research/vitriol/air/SCOPE.md).
No experimental outputs were scored or transcribed. I did not inspect the
candidate measurement tables, compute predictions or fit a model. Helm
Table 8 remains exposed from the earlier screen. Public reports were
searched for methods terms. Treat them as previously consulted if
assembling a separate blind study. No study was registered.

## Strongest further lead

The Alliance for Coastal Technologies (ACT) evaluated dissolved oxygen
sensors against Winkler references. The reports and protocols below are
CC0 1.0 per the Ocean Best Practices repository. Treat instruments sharing
a campaign as one family. A sensor calibrated at saturation is not itself
an independent reference.

* [ACT VS16-02](https://doi.org/10.25607/obp-295) and
  [VS16-05](https://doi.org/10.25607/obp-298), PDF pp. 6–8 and 11–13.
  Moss Landing logged ambient pressure hourly. The **stability** arm
  used deionized water open to the atmosphere, with reference samples
  at temperature extrema at least three times weekly. The **accuracy**
  arm used compressed gases under insulation. The count of six reference
  times and duplicate ports at three times on p. 7 belongs to the
  accuracy arm. It cannot supply the stability arm's replicate count.
  Cycling tank temperature can produce lag even in an open bath.
* The [amended protocol](https://doi.org/10.25607/obp-361.2), pp. 5–7
  and §8.1 p. 14, calls for permanent retention of raw reference
  records by the ACT Chief Scientist. The repository [miniDOT bundle](https://repository.oceanbestpractices.org/server9/api/core/bundles/12c415ce-f78d-4118-9767-461efd66886d/bitstreams)
  and [Hach bundle](https://repository.oceanbestpractices.org/server9/api/core/bundles/ed0c2e02-7832-425c-86b5-ffd34327479d/bitstreams)
  each returned only a PDF. The [publisher index](https://www.act-us.info/evaluations.php)
  linked the DO and DOII protocols and reports. I found no public
  sample-to-barometer join, wet-gas characterization or per-event
  uncertainty record there. Planned retention does not establish
  public availability.
* The [2004 protocol](https://doi.org/10.25607/obp-361), pp. 5–6,
  describes hourly pressure logging and three Winkler splits of one
  integrated sample. The near-air mixture is 20.9% O₂ and 79.1% N₂.
  The [corresponding report](https://doi.org/10.25607/obp-374) calls
  bath water air saturated (p. 4). The stated laboratory mixture falls
  outside this implementation's ordinary-air scope. Three aliquots
  also share one equilibration.

Two other screens found air-saturated pure water used as a
[bottle blank](https://doi.org/10.1186/s40645-026-00864-1) (PDF p. 6)
and a [fine-bubble study](https://doi.org/10.1371/journal.pone.0264083)
(pp. 4–5). The latter describes pure-water meter tests and a separate
Winkler comparison on bubble dispersion. Neither method section
establishes a time-matched barometer record for eligible freshwater
replicates. The article licences are CC BY.

## Conditional design for a separate preregistration

Only reconsider the ACT stability arm if a reusable, unexposed archive
can link each direct Winkler determination to actual time, water
temperature, local total pressure, zero-salinity evidence, atmospheric
composition and water-vapor conditions at equilibrium. Room humidity
alone would not establish interfacial saturation. Require evidence
of equilibration after each temperature change, admissible replicate
counts and an uncertainty budget including shared errors. Resolve
sample identities and rights without reading target values. Group
samples by independent bath preparation across all sensor reports.
Keep repeated readings and split bottles within their group.

Before unsealing, freeze the dataset and runner hashes, eligible groups,
a use-specific absolute tolerance δ in mg/L justified independently of
the observations, and the treatment of correlated uncertainties.
For an interval of admissible predictions and a measured interval,
require the greatest possible absolute difference to be ≤ δ in every
eligible group. A smallest possible difference above δ in any group
fails the claim. Ambiguity, inadequate coverage or missing controls
leaves it unverified. Run synthetic controls for dry pressure, extra
oxygen-fraction scaling, time-shifted joins and duplicate observations
first. No tolerance or uncertainty model is established by this screen.

## Source check

The [source pins](act-pins.json) include direct retrieval URLs, SHA-256
and PDF page anchors. A second fetch of each of the seven sources
[matched](act-check.txt) on CPython 3.12.14 and Poppler 25.03.0. The
publisher index as retrieved hashed to
`c1bcadb3b1bd84c3ce36ac100b00ce316a3d4f445e69de15c2abb5759aa0ccda`.
From this directory, verify the sources without saving the PDFs.

```sh
python check_act.py
```
