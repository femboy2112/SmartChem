# VITRIOL II empirical screen · 17 December 2026

**EMP remains UNVERIFIED.** Six candidate families, zero eligible holdouts.
No fit, prediction, score, registry edit or preregistration. The existing
[measured gate](../../../OPERATION_VITRIOL_2_0.md#4-independent-measurement-campaign-critical-path)
and earlier exclusions still apply. The software references below are
relative to `experiments/sandbox_foundation/` at
`f7b264a5ae30d5595d3f9f2f91961368dcb2a54e`.

Discovery used DataCite, Crossref, OpenAlex and Europe PMC searches
including “residence time distribution” with “stirred tank”, “argon
solubility water”, “Henry law noble gases”, “calcium sulfate” with
“gypsum” and “solubility benzoic acid water temperature 298”. These
were exploratory searches. I inspected bibliographic records, methods,
headers and associated text. Portions of published comparisons and
qualitative trends were visible during screening. Treat these families
as previously encountered, including their supplements and reprints.
No blinded cohort was opened. No comparison against SmartChem was made.

A [separate ThermoML audit](THERMOML.md) screens 11,923 paired
publication records, checks evaluator provenance and identifies two
additional primary-method leads for review.

The [freshwater oxygen follow-up](FRESHWATER.md) checks additional
primary papers, instrument calibrations and both USGS memo versions.

## Strongest unresolved transport lead

[Bangert, Browncross and Omar (2026)](https://doi.org/10.1016/j.ohx.2026.e00776),
§§7.5–7.5.1, and [MOSTR v3](https://doi.org/10.17632/z24ggxmg5f.3) are
one source family. The paper and dataset metadata specify CC BY 4.0.
The paper describes NaCl tracer conductivity, five-second averaging and
sources of random error. It characterizes aggregate uncertainty
qualitatively. The archive [landing page](https://data.mendeley.com/datasets/z24ggxmg5f/3)
and [file index](https://data.mendeley.com/public-api/datasets/z24ggxmg5f/files?folder_id=root&version=3)
both returned HTTP 403 here. The DataCite record is accessible. Raw
file contents, independent trial counts and per-run budgets are unknown.
The university's [software tree](https://github.com/University-of-Sheffield-MEE/Modular-Open-Source-Stirred-Tank-Reactor/tree/15a0531035935a25fea1933e6cbb161a348f63ce)
had no trial archive in its 56-entry recursive inventory.

**Next discriminator.** Retrieve the v3 file inventory, then inspect
only headers and protocol under `Test Data/Experiments`. Require linked
single-tank runs with measured volume, flow history and timebase,
inlet tracer history, initial inventory, temperature, sensor response,
window timing, independent conductivity calibration and replicate IDs.
Obtain quantitative uncertainties and correlations including shared
calibration, then audit training overlap before any preregistration.
Averaged readings from one trajectory cannot supply independent runs.

For an ideal well-mixed constant-volume tank with balanced constant
flow, the fixed reservoir in `general_coupled.py:345–377` gives
`dn/dt = Q (c_in − n/V)` for a conservative tracer. A pulse requires
known forcing or an independently established initial state. The
paper's recovered mass from outlet integration, active fraction from
the tail and fitted tanks-in-series parameters depend on the response.
Using them as independent inputs would leak the target. For a
continuous uniform averaging interval of width Δ starting at t, the
excess above constant inlet concentration is multiplied by
`(1 − exp(−Q Δ/V))/(Q Δ/V)` relative to the excess at t, by integration.
Actual discrete sampling, lag, calibration order and clock alignment
must be verified. A two-way bulk exchange is a different equation.

## Gas equilibrium

`gas_boundary_xxv.py:61–120` requires species partial pressure, a
basis-specific Henry constant and temperature. A new gas also needs
an independent, traceable parameter source and validity range.

* [Hamme and Emerson (2004)](https://doi.org/10.1016/j.dsr.2004.06.009),
  §2, Tables 2–3 and the concentration conversion following Table 3.
  The authors recorded temperature, total pressure and salinity, took
  3–4 neon samples per experiment and measured Ne by isotope dilution.
  Room air and a preservative complicate a pure-water comparison.
  I could not establish a measured run-linked dry Ne fraction and
  wet-gas correction with uncertainty. Section 2 uses Glueckauf (1951)
  for the air standard. The authors discuss its shared uncertainty.
  Isotope ratios alone do not
  determine elemental partial pressure. Separate direct Ne from the
  pressure-normalized form. The N₂ and Ar concentrations computed via
  O₂ ratios and García–Gordon oxygen solubility inherit that model.
  The repository copy has no verified redistribution license here.
* [Schwenk et al. (2022), SI](https://doi.org/10.1021/acs.jced.2c00009.s001),
  p. 3, Eq. 1, Table S1 and Figs. S1–S6. Standard moist-air conversion
  and molar volumes do not establish actual sample-level partial
  pressures, metrological budgets or replicate history. Obtain those
  records before considering this family. The SI cites Jenkins et al.
  [2019](https://doi.org/10.1016/j.marchem.2019.03.007). Its air
  convention and any shared conversions require a dependency audit.
* [Linnemann et al.](https://doi.org/10.1021/acs.jced.9b00565) is a
  useful negative control. In the [accepted manuscript](https://doi.org/10.14279/depositonce-9905),
  Tables 1 and 3 identify propan-2-ol as experimental solvent. The
  [SI](https://doi.org/10.1021/acs.jced.9b00565.s002), Tables S2–S4,
  explicitly assigns water values to molecular simulation. Statistical
  uncertainty there cannot validate measured solubility. The manuscript
  is copyright restricted, SHA-256
  `2a396104f6e9ac22cff31730700c66ff4b0c40d0338ca541caeef47e00efb1e6`.
  Both ACS supplements specify CC BY-NC 4.0.

## Solid equilibrium and speciation

* [Taherdangkoo (2022)](https://doi.org/10.17632/phmrfngcxn.1) is a
  CC BY 4.0 compilation of 42 papers from 1906–2019. Its
  [descriptor](https://doi.org/10.3390/data7100140) is an index to
  primary methods. Group rows by original experimental family. Check
  overlap with constants, hydration state, temperature, residual solid,
  saturation, matrix, density basis, replicate counts and uncertainties.
  `solid_equilibrium.py:1–31` guards Davies molarity at 25 °C and
  0.1 M ionic strength. For gypsum, explicitly resolve free ions versus
  analytical totals and neutral pairing. The vendored
  `benchmarks/solid_equilibrium_xxiii/db/phreeqc.dat:343–348,945–949`
  includes pairing and a gypsum equilibrium with an analytical
  temperature expression. Database agreement cannot supply either
  measurement independence or directly transferable molarity constants.
* [Mishra (2021)](https://doi.org/10.9734/irjpac/2021/v22i630416),
  §§2–3, Table 1 and concluding discussion, CC BY 4.0. The titrant
  volume and pH columns bear ± markers. The meaning of those
  uncertainties and the mapping of the stated repetitions to independent
  equilibrations remain unresolved. The nominal 298 K condition needs
  temperature traceability for a 298.15 K law. Trace calibration, pH
  convention, ionic strength and shared [Khouri method](https://doi.org/10.4236/ajac.2015.65042)
  (publisher retrieval timed out). A dissociation constant inferred
  from those same rows would be circular.

## Documentary checks

The nine byte pins in [sources.json](sources.json) cover five PDFs and
four metadata records. No third-party source bytes are
redistributed. Fetch only where permitted under the cited terms. Run
from this directory with Python 3.10+ and Poppler `pdftotext`. The
recorded run used Python 3.12.14 and Poppler 25.03.0.

```sh
cache=$(mktemp -d)
python3 screen.py --fetch "$cache" > "$cache/screen.json"
cmp screen.json "$cache/screen.json"
python3 -B check.py "$cache" > "$cache/controls.txt"
cmp controls.txt "$cache/controls.txt"
```

[Receipt](screen.json) and [controls](controls.txt) cover exact source
bytes, selected method anchors and four rejection cases. Run without
`--fetch` for offline replay. A changed API response, missing file or
different text layout can invalidate this check. Investigate the source
before changing a pin. Documentary checks grant no scientific tier.
