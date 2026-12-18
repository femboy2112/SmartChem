# A denominator audit and a new chromatographic lead

**18 December 2026 · EMP UNVERIFIED.** No eligible series was established.
The screen examined primary methods and provenance. It made no prediction,
parameter change, fit, holdout selection or comparison with measured outcomes.
Treat the identified publications as previously encountered. A new holdout
would require independently sealed observations and advance registration.

## Where did the pure-water reference come from?

[Goehler's 2021 FEI dissertation](https://doi.org/10.31414/eq.2021.d.131399)
names Condotta as advisor on p. 2. The same two investigators wrote the
[2026 paper](https://doi.org/10.18540/jcecvl12iss1pp24769) identified
in the earlier screen. The dissertation distinguishes three roles.

* Section 2.9, p. 48, Eq. 60 identifies a Vavrinecz correlation.
  Section 3.9, p. 69, Eqs. 96–98 use a published expression
  attributed to Bubnik, Kadlec, Urban and Bruhns (1995) to calculate
  the pure term for excess-sugar dosing.
* Section 3.13, pp. 79–80, Eqs. 120–122 explicitly refer back to Eq. 97
  for the pure term in the saturation coefficient. The percentage of
  sucrose in solution is converted to a mass ratio of sugar to water.
  For percentage p this is p/(100−p), in grams per gram. Many different
  impure samples at one temperature can thus share one calculated
  denominator. An inverse calculation would reproduce the assumed
  reference, with no new pure measurement.
* Page 134, Figure 47 compares a published table and a regression.
  The accompanying discussion distinguishes the sugarcane syrup tests
  at 40, 50 and 60 °C.

The thesis calculation cannot establish how the later paper handled
its separate claim of pure-solution separation in §2.2, pp. 4–5. For
each reported coefficient obtain the denominator's source, equation
or original sample identifier and its direct measurement chain.
Establish overlap with the thesis, the 1995 compilation and Herzfeld
before assigning any source-family independence. Shared authorship alone
does not establish sample reuse.

## A different analytical method

[Galvão et al. (2024)](https://doi.org/10.1016/j.jfoodeng.2023.111934)
report chromatography, an entire solvent mole-fraction range and
298.15–323.15 K in the
[public UDESC metadata](https://repositorio-api.udesc.br/server/api/pid/find?id=UDESC/1708).
The upper limit corresponds to 50 °C. The abstract cannot establish a
measured, independently equilibrated sucrose endpoint at exactly zero
cosolvent and that temperature. Fructose and mixed solvents are outside
the Playground law. Check that the binary observations were measured
directly and establish independence from the
[2016 work](https://doi.org/10.1021/acs.jced.5b01102). Crossref lists the
2016 paper in the 2024 references. Both institutional records name
Galvão and Robazza. The [2016 record](https://repositorio-api.udesc.br/server/api/pid/find?id=UDESC/7431)
gives 303 and 313 K. Do not infer 303.15 and 313.15 K from these rounded labels.

The institutional metadata were recovered through DSpace's public
handle resolver. Both bundle listings returned zero public entries.
[OpenAlex W4390481248](https://openalex.org/W4390481248) groups the
journal, repository and [SSRN](https://doi.org/10.2139/ssrn.4382849)
locations. Count none as a second experiment. The SSRN PDF link returned
an HTML page, and access to the journal page failed at the network proxy.
Two DataCite queries by related DOI and Zangalli AND sucrose returned
zero records. This describes access on the audit date only.

The next discriminator requires per-vessel identifiers, solvent blank
and composition basis, crystal excess and equilibration checks, liquid
temperature traces, sample and dilution masses, loss and separation
bias, chromatographic calibration, uncertainty with shared effects,
replicate lineage and lawful data access. Do not infer independent
preparations from the number of injections.

## Exclusion and access controls

[Abderafi and Abed (2023)](https://doi.org/10.3233/ATDE231043),
abstract, report 70 °C with four impurity classes in the complex
system. Those runs cannot test the six discrete pure-water rows.
[Taylor (1947)](https://doi.org/10.1039/jr9470001678) identifies pure
sucrose at high temperatures in the title. The DOI request returned
HTTP 403. Temperature coverage, materials, methods and repeats remain
unknown here. No inference rests on the word “high”.

## Documentary check

The [retrieval record](sources.json) gives URLs, UTC times, HTTP outcomes
and hashes. Two retrievals produced matching bytes for twelve objects.
SSRN HTML varied. Only its title tag and HTML format enter this check,
with both original file digests retained. Metadata, indexing and access
policies can change. Investigate drift before updating any pins.

Obtain the successful objects where permitted, placing them under their
manifest keys in a private cache. The PDFs and third-party metadata
are not bundled. From this directory with Python 3.12.14 and Poppler
25.03.0 run the [offline check](check.py) and compare to
[the recorded output](controls.txt).

```bash
python3 -B check.py "$cache" | diff - controls.txt
```

The check verifies document identity, page anchors and selected metadata.
It cannot establish primary sample independence, precision or permission
to redistribute measurement records.
