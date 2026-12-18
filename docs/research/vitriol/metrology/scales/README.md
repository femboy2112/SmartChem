# Which pH does the comparison use?

[Criteria and controls](criteria.md) at 3b80364497c036fa07986e58f7fe6fe8dc5629df
reproduced [two failures](red.txt) on the previous solver comparison.
9f5c131c25c7b4011792cc92e390e831d633625e corrects the reporting code.
The [earlier report](../harness.json) remains bound to its original
source. Use [schema 3](harness.json) for these diagnostics.

The closed cell reports −log₁₀ of a molar-standard hydrogen activity.
PHREEQC uses the molal standard. For this 25 °C convention the ratio
of the two activities is ρ* m° / c° = 0.997047 by the ideal dilute
reference limit. Take the negative logarithm after dividing the first
activity by that factor. The corresponding pH adjustment is
log₁₀(0.997047). This is the same sign as in
[open calcite](../../../../../experiments/sandbox_foundation/open_calcite_xxv.py).
This comparison adopts the solver's single-ion convention. It does
not establish an absolute single-ion observable.

On the nominal run the raw subtraction was +0.00006239. The comparable
difference is −0.00122197. [Independent decimal calculation](recheck.txt)
uses the reported activities' logarithms and checks both nominal and
effective-constant differences. The legacy K convention and existing
model errors remain. The bulk solubility estimate for the separate
nahcolite challenge has an inter-source spread. The Davies domain veto
still fires. Only the deliberately unguarded model has a molar diagnostic
against that rough proxy. No empirical verdict follows.

[44 cases](units.txt) and [eight altered references](mutations.json)
exercise these changes. From the checkout root use the previous
[environment](../comparison.json) and a single BLAS thread.

```bash
export PYTHONPATH=. OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
d=docs/research/vitriol/metrology/scales
t=experiments/sandbox_foundation/tests
sha256sum -c "$d/source.sha256"
python -m pytest -q -rs --tb=short "$t"/test_{xxv_calcite_live_phreeqc,xxiii_s4_solid_equilibrium}.py
python "$d/../mutations.py"
python -m experiments.sandbox_foundation.benchmarks.solid_equilibrium_xxiii.run_solid_equilibrium_xxiii
cmp experiments/sandbox_foundation/benchmarks/solid_equilibrium_xxiii/result_solid_equilibrium_xxiii_live_v3.json "$d/harness.json"
python "$d/recheck.py"
```
