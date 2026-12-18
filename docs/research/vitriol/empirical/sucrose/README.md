# A pure-water control for the sugar glass?

See the [follow-up methods audit](lineage/README.md) for the calculation in the 2021 thesis and the chromatographic lead.

**18 December 2026. EMP remains UNVERIFIED.** The Playground computes
a phase split from six tabulated sucrose solubilities. Its
[model](https://github.com/femboy2112/SmartChem/blob/30345bd737ae02ca76cb5b42cf52c58d9ad7947c/docs/research/vitriol/sugar/README.md) at
`cb988ffc1b1e0871261419ebdacb75bf615afa68` has no law for molasses,
mixed sugars, crystallization time or measurement uncertainty. Agreement
with its input table is a transcription check. The
[existing gate](../../../OPERATION_VITRIOL_2_0.md#4-independent-measurement-campaign-critical-path)
and [independence rules](../../../OPERATION_VITRIOL_II_2_STABLE_3_BETA.md#3-workstream-e--empirical-qualification-start-on-day-one)
still apply. This is a source screen only. No fit, locked cohort,
preregistration, simulation comparison or release credit.

## First request for evidence

[Goehler and Condotta (2026)](https://doi.org/10.18540/jcecvl12iss1pp24769)
is the strongest direct temperature match found in this screen.
The [paper](https://periodicos.ufv.br/jcec/article/download/24769/12838)
is CC BY 4.0 per the journal landing page. Section 2.2, pp. 4–5,
describes excess crystals, thermostatic control, separation of both
saturated molasses and pure solution from crystals, and refractometry,
polarimetry and chromatography. Section 3, p. 5, names 40, 50 and
60 °C. Those three temperatures are in the Playground.

* The 13 samples on p. 4 are dilutions of a commercial molasses blend.
  They cannot count as 13 independent pure-water repeats. Two analytical
  methods on one liquid do not create two equilibrations.
* The pure-solution term is the denominator of the saturation coefficient
  (Eq. 1, p. 3). Figure 2 reports coefficients and Table 1 reports fit
  parameters. Neither supplies the underlying sample-linked pure
  observations. Instrument resolution or a calibration regression
  cannot substitute for their uncertainty budget. The refractometer
  temperature after cooling is distinct from the bath setting.
* Obtain the original pure-reference records by batch and equilibrium
  vessel. Establish whether each denominator was measured independently
  or reused, including overlap with C440, Herzfeld and later compilations.
  Require traceable liquid temperatures, purity and moisture basis,
  initial masses, solvent losses, residual solid and stationarity checks,
  dilution and separation biases, calibration lineage, repeat identities
  and shared uncertainty. Establish lawful access. No such released
  record set was verified here.

## Three additional primary leads

The [inventory](inventory.json) applies the [prior ThermoML
parsers](../ii/THERMOML.md) to a new partner, sucrose
`CZMRCDWAGMRECN-UGDNZRGBSA-N`. The same 11,923 paired documents yielded
79 binary property declarations in 43 papers and 1,466 property slots.
XML and JSON metadata agreed as multisets. Each declaration lists
“Data file compiler” as the combined uncertainty evaluator. No
`nRepetitions` field was found in the earlier archive-wide audit.
A slot is a property location. It can represent an average or derived
quantity. It provides no count of independent repeats.

For the three mass-fraction or molality declarations, the additional
JSON-only check resolved the analyte and crystal as sucrose. Each is
property 1 with a liquid observable. Titles of multicomponent studies
alone would have missed their binary blocks.

| Primary publication | Block | Method label | Quantity | Slots |
|---|---:|---|---|---:|
| [Galvão et al. (2016)](https://doi.org/10.1021/acs.jced.5b01102) | 8 | Gravimetric | mass fraction | 2 |
| [Bouchard et al. (2007)](https://doi.org/10.1021/je700190m) | 14 | Gravimetry | mass fraction | 1 |
| [Jamehbozorg et al. (2018)](https://doi.org/10.1016/j.fluid.2017.12.006) | 33 | Digital polarimeter | molality | 1 |

The [institutional lead](https://repositorio.udesc.br/handle/UDESC/7431)
for Galvão returned only a DSpace HTML shell here. Its article title
gives rounded temperatures in kelvin. Verify actual measured temperature
and precision before mapping to a discrete Celsius row. For all three,
obtain primary methods, independent sample IDs and temperature budgets,
check whether endpoints were measured or imported, and resolve
composition basis and cross-study dependence. Primary reuse rights and
supplements remain unverified. Do not count the archive and its parent
papers as independent families.

## Rejection controls

* [10.1021/je700062x](https://doi.org/10.1021/je700062x), ThermoML
  block 3 property 1, contains eight solid–liquid temperature slots.
  The crystal key in that JSON block is
  `XLYOFNOQVPJJNP-UHFFFAOYSA-N` (water). A phase transition in the
  same binary mixture can concern a different solid.
* [Han, Lee and Yoo (2021)](https://pmc.ncbi.nlm.nih.gov/articles/PMC8017078/#Par7),
  Methods, “Solubility of turanose in water”. The authors describe a
  sucrose positive control at 25 °C and a stepwise precipitation
  endpoint. Temperature is outside the six discrete rows and the text
  does not unambiguously establish a pure sucrose equilibrium series.
  Copyright Korean Society of Food Science and Technology. Only the
  method paragraph bytes are pinned because the page shell varies.
* [Trespi, Roshanfekr and Mazzotti (2025)](https://doi.org/10.1021/acs.jpcb.4c08616),
  PMC11995376.1 §§2.1–2.2, CC BY 4.0. Instrument checks and
  controlled dissolution of lactose cannot validate sucrose solubility.

## Documentary replay

Discovery used Crossref, Europe PMC, OpenAlex and DataCite, including
“solubility of sucrose in water” and “sucrose solubility” with
temperature. Some requests returned HTTP 429 or timed out. Bibliography,
methods, descriptions, parts of abstracts and qualitative results were
seen. Treat these publications as encountered. ThermoML outcome numbers
were neither displayed nor compared. Any future holdout needs an
unexposed cohort, verified identities and a separate preregistration.

Run from this directory with Python 3.12.14 and Poppler 25.03.0.
Obtain the [pinned objects](sources.json) only where permitted, under
their manifest names in a private cache. Use the prior
[archive retrieval](../ii/THERMOML.md#offline-verification) for
`ThermoML.tgz`. No third-party files are bundled here.

```bash
python3 -B inventory.py "$cache/ThermoML.tgz" > "$cache/sucrose.json"
cmp inventory.json "$cache/sucrose.json"
python3 -B check.py "$cache" > "$cache/controls.txt"
cmp controls.txt "$cache/controls.txt"
```

[Controls](controls.txt) matched on two retrievals. The eight pins
cover the journal page and PDF, a method paragraph, an XML paper,
three Crossref records and the DSpace shell. Changed metadata or layout
may break replay. Preserve earlier pins and investigate before updating
them. These checks verify the documents and field extraction only.
