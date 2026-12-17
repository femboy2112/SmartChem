# Closed calcite standard states · #165

In v1.6.1 (`14dfec86a3f03237e134d2152019f32fb39e3f79`) the API ladder
correctly demoted the legacy replay. The coupled receipt still reported
formula support on the strength of temperature alone. All seven constant
descriptors named a 1 mol/L standard state even in the molal replay.
The [baseline replication](before.json) reproduced this conflict despite
[50 passing tests](before-tests.txt). Nine new [controls](red.txt) failed
at `b80c1645b58e6cbfd79afd870ce5091af24eab0b`.

## Observed effect

The [repair](source.sha256) at `08c7ed95ca749e4a2370d8696f9c3f35356d7c77`
applies to the research calculator. Each executed K carries its own
canonical standard-state units in the existing audited rate descriptor.
The standalone and coupled receipts derive a typed verdict from these
units, across all labelled constants and both molar activity law types.
A conflicting or partly unlabelled set cannot establish support. A wholly
unlabelled set receives only the temperature check. Raw kernel receipts
assume honest declarations by the model builder. They cannot independently
authenticate arbitrary caller-supplied K values.

The calcite API also checks the verdict against the spec and compares each
phase receipt to the source-domain claim in the evidence identity. A swapped
basis or contradictory source label raises `SimulationSpecError`. An
out-of-domain temperature still aborts integration. The controls include
an injected substitution of the legacy builder under a transported spec.

[Predeclared replication inputs and checks](before.txt) fix the XXIII-S4
closed cell and both residual tolerances. These are previously known
model comparisons. The reference uses PHREEQC with the pinned database
and the SmartChem model uses nominal constants from the PHREEQC and
MINTEQ databases. Their source families overlap. For the reported
residual use 100 × (Ca in mol/L / (reference Ca in mol/kgw × 0.997047 kg/L)
− 1). The density is the pure-solvent standard-state factor.

| Basis | Raw and phase verdict | Calcium (mol/L) | Residual |
| --- | --- | ---: | ---: |
| as_tabulated_molal | LEGACY_REPLAY_BASIS_MISMATCH | 0.00012300896033886222 | +0.297851% |
| converted_to_molar | SOURCE_CONSISTENT_MOLAR | 0.00012263505264458626 | −0.007022% |

The [live rerun](after.json) returned PHREEQC Ca = 0.00012300690436987488
mol/kgw with saturation index zero. The two calcium values and residuals
match the saved baseline exactly in this environment. Both runs verified
Ca, C, H, O and charge within declared resolution. All seven log₁₀ K shifts
matched the independently enumerated aqueous stoichiometric sums times
log₁₀(0.997047) within 8 × 10⁻¹⁶. These digits enable replay of the
numerical comparison. They carry no physical precision claim. The measured
validation rung remains false.

## Scope and compatibility

- The API defaults to transported constants. The original low-level XXIII
  harness still defaults to legacy replay. Its historical JSON remains
  byte-identical at SHA-256
  `96d28bdea0614e9f3edc880a24ea45e592a443e1407be3efd71ec56f00b52791`.
- The research calcite phase wire now carries `source_domain`,
  `standard_state_basis` and `standard_state_verdict`. Corrected descriptors
  and source provenance change model, run, observation and evidence digests.
  Replay older identities with the original revision. The production
  package and frozen 1.6 machine contract are untouched.
- Other worlds keep their existing API phase wire. The raw receipt now
  explicitly scopes a temperature-only check where basis was unaudited.
  Shared module changes also change the XXV open model's code-closure hash.
  Existing pinned records must use their original code. No registration,
  historical measurement verdict, audit pin or science manifest was edited.

## Local checks

- [CPython 3.12.14](regression312.txt) passed 209 tests with zero skips,
  including the live reference. The open calcite kinetic-scale test produced
  four SciPy finite-difference overflow warnings. An isolated rerun of
  `test_steady_state_independent_of_kinetic_scales` from a v1.6.1 source
  archive produced the [same warning block](original-warning.txt).
  The underlying open-system solver warning remains unresolved.
- [CPython 3.10.22](regression310.txt) passed 187 tests with zero skips
  in the selected suites. Live reference and open calcite suites were
  excluded from that run.
- The baseline selection used the live calcite, XXV verdict, XXIV standard
  state and XXIV general API suites plus five XXIII-S4 checks covering
  frozen calcium, independently rederived conservation, receipt agreement,
  database hashes and database drift. It omitted the new discriminator.
  To reproduce the nine failures, run the new test file at the test-only
  commit above. The fix adds two further tests for builder substitution,
  temperature scope and invalid basis declarations.
- Ruff found no new diagnostics on the touched Python files. Its full
  configuration still reports 35 pre-existing findings there. The new
  tests and replication script pass Ruff.

## Reproduction

From the checkout root, use Bash with the [recorded environment](environment.txt).
The Python 3.12 run includes phreeqpython 1.6.2 and the
[database hash checks](hashes.txt). The Python 3.10 environment lacked
phreeqpython and ran only the ten suites listed in the common selection.

```bash
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
d=docs/research/vitriol/basis
t=experiments/sandbox_foundation/tests
sha256sum -c "$d/source.sha256"
common=("$t"/{test_calcite_basis_receipts,test_xxv_standard_state_verdict,test_xxiv_standard_state,test_xxiv_sim_api_general,test_xxiv_p0_certification,test_xxiii_s4_solid_equilibrium,test_sim_api_v2alpha,test_general_kernel_xiv,test_general_kernel_p0_xv,test_general_coupled_xv}.py)
# Python 3.10
python -m pytest -p no:cacheprovider -q -rs --tb=short "${common[@]}"
# Python 3.12
python -m experiments.sandbox_foundation.science.verify_hashes
python -m pytest -p no:cacheprovider -q -rs --tb=short "${common[0]}" "$t/test_xxv_calcite_live_phreeqc.py" "${common[@]:1}" "$t/test_xxv_open_calcite.py"
PYTHONPATH=. python -B "$d/replicate.py" > /tmp/basis-replication.json
cmp "$d/after.json" /tmp/basis-replication.json
```

For the original contrast, run the same [probe](replicate.py) by absolute
path with `PYTHONPATH=.` from the v1.6.1 root, and compare to
[before.json](before.json). Byte comparison assumes identical runtime,
libraries and floating-point behavior. The regression checks use the
declared numerical tolerances.
