# Stirred vessels and gas dilution · 18 December 2026

**EMP remains UNVERIFIED.** At SmartChem
`8a78a6f17ca88c3fc910fd90f050d5804c9c2424`, none of these six
families established disjoint measured repeats with all required
boundary, observation and uncertainty records. No preregistration,
parameter fit, trial prediction, holdout score or release credit.
The [measurement gate](../../../OPERATION_VITRIOL_2_0.md#4-independent-measurement-campaign-critical-path)
and [continuation rules](../../../OPERATION_VITRIOL_II_2_STABLE_3_BETA.md#3-workstream-e--empirical-qualification-start-on-day-one)
apply unchanged.

Discovery used DataCite, Europe PMC and Crossref, including “residence
time distribution” with “conductivity”, “mixing tank” with “salt”,
“CO2 decay” and “controlled chamber” with “tracer gas”. Some DataCite
requests timed out and OpenAlex search returned HTTP 429. Prior exposure
includes metadata, methods, headers, auxiliary fluorescence calibration
text and qualitative comparisons, including the Park discussion within
§3.2. Downloaded files include full source bytes for digest checks. No
withheld response series was decoded for analysis. Group papers,
supplements, reprints and software by original experiment. This search
does not establish independence from all prior calibrations.

## MOSTR v3 and its measurement chain

[Bangert, Browncross and Omar](https://doi.org/10.1016/j.ohx.2026.e00776)
and [v3](https://doi.org/10.17632/z24ggxmg5f.3) are CC BY 4.0. On
recheck, the [landing page](https://data.mendeley.com/datasets/z24ggxmg5f/3)
and [file index](https://data.mendeley.com/public-api/datasets/z24ggxmg5f/files?folder_id=root&version=3)
returned HTTP 403. DataCite supplies no direct content URL. JATS
PMC13196060.1, sections s0195 and s0235–s0240, describe CSV export,
five-second averaging and qualitative aggregate uncertainty.
See the [prior review](../ii/README.md#strongest-unresolved-transport-lead)
for leakage through response-derived pulse mass, tail and model fits.

The [Sheffield software](https://github.com/University-of-Sheffield-MEE/Modular-Open-Source-Stirred-Tank-Reactor/tree/15a0531035935a25fea1933e6cbb161a348f63ce)
at `15a0531035935a25fea1933e6cbb161a348f63ce` (MIT) adds three
discriminators. Its deployment for specific v3 trials is unverified.

* Under `microcontroller/src`, `main.cpp:123,150–157` schedules
  conductivity every 100 ms, inflow every 500 ms, temperature every
  second and reporting every two seconds. `tasks/ConductSensor.cpp:43–46`
  applies temperature compensation before dispatch. Inflow uses
  elapsed time, pulse differences and correction factors in
  `tasks/FlowSensor.cpp:42–55`.
* `tasks/HomeAssistant.cpp:74–80,131–158` averages events per
  channel, emits values without sample counts and resets counts on
  successful send. The time-series queries in
  `infrastructure/grafana/dashboards/mostr.json:808,927,1038,1132`
  average reports over `v.windowPeriod`, omitting empty windows.
  A five-second label alone cannot identify the event weights or times.
* `main.cpp:37–43` binds `flow_rate` to inflow and `flow_rate2` to
  the stirrer encoder despite similar labels. The dashboard uses
  `_flow_rate` for input and `_flow_rate_2` for rpm. Verify actual
  entity mappings before treating any column as flow. Neither mapping
  establishes independently measured outflow.

**Next discriminator.** Obtain the v3 manifest and run-linked channel
dictionary. Check the acquisition path, software hash, calibrations,
packet counts, clock, missing events, query bounds and actual window.
Require independent run IDs, measured volume, balanced flows, initial
and inlet stocks, mixing checks, temperatures and correlated uncertainty
budgets. Unverified acquisition rules block a physical comparison even
if a plotted curve can be recovered.

## Independent publication leads

* **Two conductivity probes.** [Onyemelukwe et al.](https://doi.org/10.1021/acs.cgd.8b00853),
  [author manuscript](https://repository.lboro.ac.uk/articles/9240605)
  pp. 10–12 of PDF 16823102, §2.3 and Figs. 3–4 (CC BY-NC-ND 4.0).
  Water-only NaCl trials use 100 mL stages, nominal rates of 25, 50
  and 70 mL/min, synchronized one-second records and a response-dependent
  stop. Even the single-stage test measures downstream in a second
  vessel. Recover the paired traces, tubing lag, sensor response,
  pump and volume uncertainties, background, temperature, censoring
  and independent repeats. A series flow cannot be assumed to be an
  equal counterflow. The [fileset](https://doi.org/10.17028/rd.lboro.6429194)
  (CC BY-NC 4.0) has seven files. The sole RTD-labelled file 13612217
  contains three EMF images with no Word table, embedded workbook or
  chart part. Five FBRM filenames do not identify five tracer repeats.
* **Reported triplicates.** [Hug et al.](https://doi.org/10.1016/j.mex.2026.103925),
  PMC13141772.1 sec0006 and sec0010–11, [ETH archive](https://doi.org/10.3929/ethz-c-000799375)
  (both CC BY 4.0). The switched feed passes through a heat exchanger
  and optical cell. The paper gives a mass-flow setting, a 0.02 s
  recording interval and triplicates. In `Figure_5A.xlsx`, sheet 1
  rows 1–3 identify one normalized intensity column per **temperature**
  (25, 65, 105 °C). They do not identify three independent runs.
  Normalization uses blank and plateau. Obtain individual unnormalized
  records, independent reference levels, mass-to-volume conversion,
  sensor response, uncertainties and an applicable transport model.
* **CO₂ chambers.** [Park et al.](https://doi.org/10.3390/ijerph192013556)
  §3.2 (CC BY 4.0) specifies 8 m³, 25 °C, initial and outdoor conditions,
  three heights and nominal one air change per hour. The mixing fan
  stops before decay. The data availability statement says “Not
  applicable”. [Du and Siegel](https://doi.org/10.1021/acs.est.3c00756)
  §2.4 and Table 3 (CC BY-NC-ND 4.0) describe separately controlled
  supply and return, center and return sensors over 30 hours and model
  development on the chamber series. The [supplement](https://doi.org/10.1021/acs.est.3c00756.s001)
  (CC BY-NC 4.0) lists one PDF. Neither review established an independent
  run manifest with metered flows and uncertainties, leakage, sustained
  mixing, background history, gas basis, sensor calibration and clock.
  Heights and sensors within one chamber do not replicate a trial.
* **Gas metrology.** [Bryant](https://doi.org/10.1016/j.flowmeasinst.2018.03.004),
  §§2.2, 3.2 and 3.4 (PMC6508632.1, text mining terms), gives traceable
  calibration, repeatability and uncertainty for steady exhaust-duct
  dilution. This cannot establish transient CO₂ chamber data or an
  independent flow for a decay used to infer its own ventilation rate.

## Reproducible checks

`controls.py` uses synthetic paired Na⁺ and Cl⁻ in a well-mixed volume
with balanced constant flow. For each ion, the `fixed_activity` exchange
in `experiments/sandbox_foundation/general_coupled.py:345–377,829–837`
gives dn/dt = Q(cᵢₙ − n/V). Thus the excess concentration decays as
exp(−Qt/V). The check covers 61 times for both ions, net charge and
the integrated signed fluxes. It assumes linear observations and
ideal arithmetic, with no instrument calibration claim.

For samples every 0.1 s and reports at 2 and 4 s, a synthetic window
(0, 5] averages only the first 40 samples. Their mean normalized excess
is r(1 − r⁴⁰)/(40(1 − r)), where r = exp(−0.1 Q/V) in seconds.
Both a continuous five-second mean and the mean of all 50 events
differ by over 0.02 in this fixture. Missing the 4 s report can
give one 20-event and one 40-event message by 6 s. Their unweighted
mean differs from the event mean. This demonstrates non-equivalence
of observation rules without asserting any actual packet loss.

[Documentary checks](methods.json), [mutation and synthetic controls](controls.txt)
and [related tests](tests.txt) record the results. Run from the repository
root with science dependencies and Poppler.
The spreadsheet reader and mutation fixture stop at the third header
row and do not pass later rows to the XML parser. ZIP buffering and
the digest check can read bytes beyond the header. The receipt used
Python 3.12.14, NumPy 2.5.5, SciPy 1.18.1, pytest 9.2.0 and Poppler
25.03.0. Download only where permitted.
No third-party files are redistributed. The ETH download page was
intermittent (HTTP 500). The linked repository API supplied identical
bytes. For offline replay, point `cache` at an existing directory
of pinned source files and omit `--fetch`. Inspect changes to upstream
metadata before revising any digest.

```sh
set -eu
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
D=docs/research/vitriol/empirical/stirred
M=docs.research.vitriol.empirical.stirred
cache=$(mktemp -d)
python -B -m "$M.methods" --fetch "$cache" > "$cache/methods.json"
cmp "$D/methods.json" "$cache/methods.json"
python -B -m "$M.controls" "$cache" > "$cache/controls.txt"
cmp "$D/controls.txt" "$cache/controls.txt"
python -B -m pytest -q -p no:cacheprovider \
  experiments/sandbox_foundation/tests/test_vii_affine_trajectory.py \
  experiments/sandbox_foundation/tests/test_xviii_flux_ledger.py
```
