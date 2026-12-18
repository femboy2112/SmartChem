# Aqueous standards and speciation screen · 18 December 2026

**EMP remains UNVERIFIED.** Twelve source objects describe six documentary
groups. No group here has established all the inputs, replication,
measurement uncertainty and independence needed for a holdout.
The [discovery filter](SCREEN.md) was committed at
`780ed449661b29d751295300b4b4d50470b30239` before these searches.
This is a methods audit with no fit, model prediction, score, change to the
registry or approval to open a holdout.

## Best lead for an existing model

[Sit et al. (2023)](https://doi.org/10.1039/d2ra07944e),
[PMC10390803, version 1](https://pmc.ncbi.nlm.nih.gov/articles/PMC10390803/),
*Materials*, *Solution preparation*, *Potentiometric measurements* and
[SI p. 2, Fig. S1b](https://pmc-oa-opendata.s3.amazonaws.com/PMC10390803.1/RA-013-D2RA07944E-s001.pdf)
identify **triplicate potentiometric measurements** in bulk 25 mM acetic
acid, pH versus total volume of NaOH added. The report describes daily
electrode calibration against reference standards and a temperature
probe. The published article declares CC BY-NC 3.0. The versioned PMC
media inventory lists one supplement and seven images. This inventory
does not establish whether another archive contains the original runs.

The same paper's Fig. 3 (PDF p. 6) describes a three-measurement average
for infrared intensities and uncertainty within the plotting symbols.
Fig. 5b (PDF p. 8) shows bulk acetic acid by Raman with a qualitative
uncertainty statement. Neither caption supplies a quantitative uncertainty
budget for the potentiometric readings. The spectroscopy, potentiometry
and article mirrors belong to one study. Keep the confined samples and
simulated results outside bulk validation.

**What would change the decision.** Obtain the unscored original
S1b run sheets with independently identified preparations, complete
initial composition, assayed stock amounts, starting and delivered
volumes, cumulative dilution, gas exposure and equilibration, measured
sample temperatures, the electrode scale and reference standard lot
lineage. Require per-reading uncertainty with coverage convention and
shared calibration, temperature and volume terms. Trace any overlap with
Harned-cell metrology and constants. The methods and figures checked here
do not establish those links. A visible temperature probe alone cannot
confirm the 298.15 ± 0.01 K admission in
`experiments/sandbox_foundation/aqueous_equilibrium.py:120–121`.
Do not reconstruct a missing initial inventory from the observed
equivalence volume. The latter would make the input depend on the target.

At baseline `4ee8b046f1936a849c07b8200ed5bcf351b6e596`,
`experiments/sandbox_foundation/general_equilibrium.py:162–194` admits
acetate and sodium inventories with implicit solvent. If the starting
solution has only the neutral acid at total concentration C₀ in volume V₀,
the only addition is sodium hydroxide at concentration B in cumulative
volume v, volumes add and no material leaves, the component concentrations
are C₀ V₀/(V₀ + v) and B v/(V₀ + v). Either needs v/V₀. A shared scaling
of both volumes cancels, whereas v alone leaves the concentrations
undetermined. An independently documented ratio or final volume with
the relevant stock data could also suffice. Additional chloride or other
unmodeled charge breaks this mapping. Electrode pH needs an explicit
observation convention, including activity basis and junction effects.
This argument establishes input requirements only.

## Other methods and limitations

- [Oliver and Davis (1973)](https://doi.org/10.1139/v73-106),
  pp. 698–702, Crossref abstract, reports Raman and infrared work in
  H₂O and D₂O at 25 °C with integrated intensities from 0.01 M to
  saturation. Obtain the primary sodium-only H₂O data and methods.
  Check any sample's actual strength against the model domain, resolved
  bicarbonate versus carbonate response, independent sensitivities, CO₂
  exchange, volume basis, replication, budgets and use terms. Publisher
  PDF access returned HTTP 403. An open-access index pointing to the
  same URL provided no independent source. The isotope solvent and
  concentrated rows cannot stand in for dilute ordinary water.
- [Rudolph, Irmer and Königsberger (2008)](https://doi.org/10.1039/b713254a),
  [PMID 18259623](https://pubmed.ncbi.nlm.nih.gov/18259623/), abstract,
  discusses sodium and potassium. The explicitly quantitative passages
  refer to potassium salts. The mixed-carbonate operator at
  `general_equilibrium.py:315–323` tracks sodium. Require evidence of
  a matched sodium experiment before proposing this route. Both RSC
  article endpoints returned HTTP 403 and the Murdoch landing page
  yielded a portal shell. Reuse terms remain unresolved.
- [Echtermeyer et al. (2021)](https://doi.org/10.1177/0003702820973275),
  [PMID 33107761](https://pubmed.ncbi.nlm.nih.gov/33107761/), abstract,
  and [RWTH dataset](https://doi.org/10.18154/rwth-2024-01177), DataCite
  description. The dataset lists acetic acid titrations. Method A
  calibrates using calculated ideal equilibria. Method B fits ideal
  equilibria to spectral areas to obtain constants during calibration.
  Such fitted assignments cannot independently validate the assumed
  law on the same signals. Check raw spectra and a separate, independent
  calibration before reconsideration. RWTH returned a browser challenge
  and the publisher PDF returned 403. The [supplement record](https://doi.org/10.25384/sage.13337502.v1)
  states “In Copyright”. No dataset reuse terms were verified.
- [Martínez (2018)](https://doi.org/10.21577/0100-4042.20170216),
  *Química Nova* 41, PDF pp. 2–4, Fig. 3 and Table 2,
  [Figshare v1](https://doi.org/10.6084/m9.figshare.6943769.v1), CC BY
  4.0. The reported 298 ± 1 K does not establish admission. Conductivity
  after successive drops is a correlated series. Repeated drop-volume
  determinations cannot supply independent chemical preparations. A
  conductivity observation model needs independently constrained
  mobilities, blanks and temperature dependence. Neither the fitted
  Ostwald dilution relation nor a dissociation fraction calculated
  with an assumed constant can substitute. The file inventory lists
  three figures and two spreadsheets. Both spreadsheet redirects
  returned HTTP 404 here. No spreadsheet contents were verified.
- [Bates, Siegel and Acree (1943)](https://doi.org/10.6028/jres.030.025),
  NBS paper starting p. 347, PDF pp. 3, 5–6. A hydrogen–silver chloride
  cell requires a chloride activity convention. The paper discusses
  Harned and Ehlers, and includes additional electrolyte species outside
  the acetate-only inventory. This is a useful exclusion control.
  The archive is publicly accessible. No redistribution rights assumed.

For a linear two-band optical hypothesis, a corrected signal ratio
R = q α/(1 − α) with unknown positive relative sensitivity q cannot
identify a dissociated fraction α. For any R > 0 and 0 < α < 1 choose
q = R(1 − α)/α. Independent calibration and band selectivity must be
demonstrated. This is an identifiability example, with no assertion
that either optical study implements exactly this signal law.

## Reproduction and disclosure

Discovery used Crossref, DataCite and Europe PMC title and abstract
queries for aqueous acetic acid dissociation, NMR, Raman, conductivity
and carbonate speciation, then DOI lookups, PMC, OSTI and publisher
records. An OpenAlex search returned 429, though individual DOI lookups
worked. Methods, input conditions and some qualitative published
conclusions were visible. Numeric responses were masked or omitted from
the review output. Full article bytes contain results. These are
previously encountered sources. No sealed independent cohort has been
established. No numerical outcome informed screening, model choice,
acceptance criteria or scoring. The [earlier ThermoML findings](../ii/THERMOML.md)
and exclusions in `benchmarks/measured_buffers_xxiii/CONVENTION_BRIDGE_VERDICT.md`
§5 and `benchmarks/acetate_phreeqc/PREREGISTRATION.md` §0 under the
sandbox remain in force.

The [source inventory](sources.json) provides exact byte hashes and URLs.
No third-party documents are redistributed. Run the [audit](audit.py)
from this directory with a trusted copy of the code and inventory.
Use only where the source terms permit. Omit `--fetch` for a populated
cache. Do not silently repin changed metadata.

```bash
cache=$(mktemp -d)
python -B audit.py --fetch "$cache" > "$cache/check.json" 2> "$cache/warnings.txt"
cmp check.json "$cache/check.json"
cmp poppler.txt "$cache/warnings.txt"
python -B controls.py "$cache" > "$cache/controls.txt"
cmp controls.txt "$cache/controls.txt"
```

At `ff84a7415bd36c94ba15f1d9ba0415782ae9797f` the [receipt](check.json)
matched a second fetch of all twelve objects. The [control output](controls.txt)
matched on CPython 3.12.14 and 3.10.22, curl 8.14.1 and Poppler 25.03.0.
An initial NBS page-count check failed because a file-signature utility
reported 14 pages. Both `pdfinfo` and the extracted text show 13.
The corrected check requires 13. Poppler emitted two [warnings](poppler.txt)
on the Sit PDFs. The JATS and PDF spectroscopy captions were checked
separately. The methods check does not validate graph coordinates.

[Controls](controls.py) reject a changed byte in every document, missing
or extra inventory, drift in version, retraction flag or SI linkage,
and removal or transfer of a replication statement. Two exact rational
examples test only the volume and sensitivity arguments. A future
experiment needs a fresh exposure review and a separately committed,
fully pinned preregistration before any evaluation.
