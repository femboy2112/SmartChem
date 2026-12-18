# Closed calcite metrology correction for #165 and #197

See the [subsequent pH correction](scales/README.md) for the current live report.
The files and hashes below describe c966e56b5089f4a9814004dfc2d1c6ec055ba128.

A one-kilogram initial water charge hid an amount-versus-molality error.
With phreeqpython 1.6.2, `Solution.total("Ca", "mol")` returned the **amount**
of dissolved calcium. The archived XXIII-S4 result reported this under
`Ca_total_molal`. Even with 1 kg initially, saturation changes the mass of
solvent. The archived number reproduces the **amount**.

Use the [new comparison](comparison.json) for the corrected interpretation of
the earlier [basis results](../basis/after.json). Keep the original result
JSON and the original basis records with their code revisions. The original
basis reproduction script tests the old amount label. Its old assertion
should fail against the corrected calculator.

## Reproduction and scope

* The review began with #197 at `3237f1385b0332edc49c0af63d7bc5fa91af383f`.
  [Criteria](criteria.md) were fixed at
  `a6297268d18df8c507c117c8c403bed48378d1ba` after an exploratory finding
  in #188. This is retrospective software verification.
* At `192b67e90bba800ef77d67ae36a992b722ba1254`, the [baseline](before.json)
  and [failing test](red.json) showed the discrepancy against a sum of
  species molalities. The latter file is the array of original pytest lines,
  including line endings.
* The repair is `eb7cb5251bbc83b07572b3556b793b955790be8b`.
  [Source hashes](source.sha256) identify the relevant calculator, tests,
  scripts and raw outputs. Both runs used the same phreeqc.dat database
  with saturation index zero at 25 °C. A separate PHREEQC input deck
  with SELECTED_OUTPUT reports Ca in mol/kg water. USER_PUNCH supplies
  TOT("water") and SOLN_VOL. They agree with the corrected wrapper.
  Both interfaces share one solver and database. This is a check on
  unit semantics, with no independent physical evidence.

The 1 kg case returned 0.00012300690436987488 mol dissolved Ca,
0.999998494686005 kg water and 1.0029635747491912 L of solution.
Dividing by water mass gives **0.00012300708953416823 mol/kgw**.
Dividing by solution volume gives **0.00012264344136389492 mol/L**.
These digits support numerical replay only. The four calcium species in this
specific pinned solution each carry one Ca atom. Their summed molalities
match the first quotient. At 2 and 4 kg initial water the extensive quantities
scale accordingly while both concentrations stay within the declared
numerical tolerance.

For the XXIV dilute metric, divide the modeled molarity by the reference
molality times the pure-water factor 0.997047 kg/L, then subtract one.
The actual-volume metric instead compares molarities directly. Its equivalent
factor is 0.9970436812085347 kg water per L. Solution density includes
solute mass and is larger at 0.9970574594094036 kg solution per L.

| Kernel basis | Ca in mol/L | XXIV dilute residual | Actual-volume residual |
|---|---:|---:|---:|
| Legacy replay | 0.00012300896033886222 | +0.297700% | +0.298034% |
| Transported K | 0.00012263505264458626 | −0.007173% | −0.006840% |

Both satisfy the original XXV comparison thresholds without changing any
kernel input. Calcium, carbon, hydrogen, oxygen and charge verified within
declared resolution. Legacy replay still fails the formula-domain gate.
Neither basis has measured validation. The model, observation and run
digest values match [the prior two scenarios](../basis/after.json).
The corrected reference details change the **evidence** digests.
In particular, the nominal API comparison describes a recorded XXIII-S4
benchmark. Other user inputs do not inherit a measured or independently
recomputed comparison.

## Wire and compatibility

The live reference now returns `Ca_total_mol`, `water_mass_kg`, `volume_L`,
`kgw_per_L`, corrected `Ca_total_molal` and `Ca_total_molar`.
Use the last field in place of the obsolete `Ca_total_molar_via_density`.
The XXIII benchmark keeps the legacy basis and writes a distinct
`result_solid_equilibrium_xxiii_live.json` with schema
`solid-equilibrium-xxiii/2`. Its Ca and ionic-strength residuals compare
like units using actual solution volume and water mass. The raw mixed-unit
residual and derived `Ca_total_molal_equiv` have been removed. The archived
XXIII-S4 JSON retains SHA-256
`96d28bdea0614e9f3edc880a24ea45e592a443e1407be3efd71ec56f00b52791`.
This repair covers the closed calcite comparison only. In particular, the
separate archival nahcolite diagnostic compares unlike scales without a
solution conversion and cannot establish a quantitative physical error.

The registry, audit pins, manifests, initial chemistry and 1.x contract are
unchanged. The same three designated live test cases run with additional
checks. #189 and #196 pin database files in this directory. Those files
remain unchanged. Earlier record hashes refer to their own revisions.

## Local verification

[200 focused cases](focus.txt) passed without skips, including the
[three designated live controls](live.txt). A separate [workbench and server
run](workbench.txt) passed all 59 cases. Four SciPy overflow warnings
arose in the pre-existing open-calcite kinetic-scale test. The [mutation
run](mutations.json) accepted its positive control and rejected eight
separate inconsistencies in the reference. [Pinned file checks](pins.txt)
agreed before and after the focused tests and [XXIII harness](harness.json).
These are local, single-CPU runs. Hosted CI, the complete science workflow
and merged-main checks are separate obligations.

Use Bash from the source checkout with the environment recorded in
[comparison.json](comparison.json). At the receipts commit, the source
checksum check covers files from the implementation and the evidence
scripts added alongside these notes.

```bash
export PYTHONPATH=. OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
export MKL_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1 BLIS_NUM_THREADS=1
d=docs/research/vitriol/metrology
t=experiments/sandbox_foundation/tests
sha256sum -c "$d/source.sha256"
python -m experiments.sandbox_foundation.science.verify_hashes
python -m pytest -q -p no:cacheprovider -rs --tb=short "$t"/{test_calcite_basis_receipts,test_xxv_calcite_live_phreeqc,test_xxiii_s4_solid_equilibrium,test_xxv_standard_state_verdict,test_xxiv_standard_state,test_xxiv_sim_api_general,test_xxiv_p0_certification,test_sim_api_v2alpha,test_xxv_open_calcite,test_xxv_science_status}.py
python -m pytest -q -p no:cacheprovider -rs --tb=short "$t"/test_vitriol_{lab,server}.py
python "$d/compare.py"
python "$d/mutations.py"
python -m experiments.sandbox_foundation.benchmarks.solid_equilibrium_xxiii.run_solid_equilibrium_xxiii
python -m experiments.sandbox_foundation.science.verify_hashes
```
