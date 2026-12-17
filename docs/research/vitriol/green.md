# V3 and V4 • Separate a balanced history from an accurate endpoint

**Research software, source only.** The numerical result covers a declared neutral affine model. Empirical validity, parameter uncertainty, transient state accuracy and general nonlinear dynamics remain open. No 1.x API, verdict, wheel or simulation default changed.

## Provenance

- Baseline `b4209dd4e2e71fa907e9037be2da56263d3ff11c`. Commit `c8c2bda10ddd438ae2f804cf4401863823aa2e17` isolated the six [Green](../principia_chemicae/GREEN.md) files unchanged from [#184](https://github.com/femboy2112/SmartChem/pull/184) at `a3cdb09b9f83c7cf1529879c00e2a466428a2030`. Its linked receipt describes that earlier run.
- Test commit `597edf0fa879444f95eba526bbbd7308dc9dd940` caught a negative inventory accepted under the old replay tolerance. The endpoint controls failed on the then-absent API. The six-cell fixture was previously examined in #184. This is a reuse of a known counterexample, with the numerical criterion for this experiment fixed before the new solver ran.
- Implementation `45abf3b4f0d30e319728c5ad659a63b55a6165b5` rejects even tiny negative recorded subflow endpoints and boolean durations. It adds [endpoint resolution](../../../experiments/sandbox_foundation/green_endpoint.py), [probes](../../../experiments/sandbox_foundation/green_endpoint_probe.py), and [closed-form and mutation controls](../../../experiments/sandbox_foundation/tests/test_green_endpoint.py). The [machine receipt](green_endpoint.json) includes the module hashes, signed-history source pins, environment, normalized upper bounds as exact fractions, and display approximations.

## Run it

From a clone with the development dependencies installed, run

```bash
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
python -m experiments.sandbox_foundation.green_endpoint_probe
python -m experiments.sandbox_foundation.principia_green_probe
PY="$(command -v python)" scripts/run_suite.sh experiments/sandbox_foundation/tests/{test*green*.py,test_general_coupled_xv.py,test_general_kernel*x*.py,test_xxv_reactive_grid.py}
ruff check experiments/sandbox_foundation/{*green*.py,tests/test*green*.py}
```

Python callers pass a `CoupledWorld`, its initial inventory and an `EndpointContract` into `resolve_endpoint`. The requested observation is the final inventory vector in moles in the world's slot order. Only `WITHIN_TOLERANCE` exposes an accepted `endpoint_mol`. The two `INCOMPLETE` statuses distinguish an insufficient Taylor budget from an exhausted step budget. Verification failures and unsupported inputs raise `ValueError`. Call `verify_endpoint(world, initial, contract, result)` with the **expected** inputs. This repeats the solve, checks signed channels against a floating block exponential, and requires the same in-process values even for unsuccessful attempts. A matching replay derives no authority over the origin of the inputs.

## PROVED LOCAL • endpoint enclosure

The finite model is a single fixed, isothermal, first-order mass-action world. Transfers use the declared conductance, volumes and partition. Nonnegative constant feeds and fixed-activity reservoirs enter as affine terms. An empty reservoir gives a drain. No bulk exchange, fast projection, negative constant removal, charged species, or changing boundaries enter this endpoint calculation. The admitted generator has nonnegative off-diagonals. Adding a sufficient scalar multiple of the identity makes the full matrix nonnegative. The exponential series of the shifted matrix has nonnegative entries, and undoing the shift multiplies by a positive scalar. Thus the exact trajectory from nonnegative initial amounts stays nonnegative.

Append a constant coordinate 1 to the amounts in moles. Assemble the unsplit matrix \(H=T G\) in exact rational arithmetic on the represented binary64 declarations. Here \(T\) is the duration in seconds. The matrix uses the numerical values in these fixed units. Assembly reads the species declarations and channel coefficients independently of both the BDF right hand side and the floating exponential replay. These routes share the declared model.

Set \(w_0=y_0\) and \(w_{k+1}=H w_k/(k+1)\). For the sum through degree \(d\), the first omitted term is \(w_{d+1}\). If this vanishes, all later terms vanish. Otherwise for \(q=\|H\|_\infty/(d+2)<1\), each subsequent term has infinity norm at most \(q\) times the previous one. Hence every inventory lies in its partial-sum interval \([c_i-r,c_i+r]\), with \(r=\|w_{d+1}\|_\infty/(1-q)\). We require \(r\le a/8\) before assessing trials, reserving at least seven eighths of the absolute budget for solver and splitting error.

For a computed binary64 endpoint \(x_i\), positive absolute tolerance \(a\) and nonnegative relative tolerance \(b\), triangle inequalities give

\[
\frac{|x_i-y_i(T)|}{a+b|y_i(T)|}
\le \frac{|x_i-c_i|+r}{a+b\max(0, |c_i|-r)}.
\]

The maximum right-hand side must be at most one. Exceeding one fails to prove accuracy and prompts refinement. Exact fractions determine comparisons. The integration uses 1, 2, 4, … macrosteps up to the fixed cap, retaining all attempts. Finite controls limit this path to 16 neutral slots, 64 Taylor terms, 32 macrosteps per attempt, 200,000 derivative calls per ledger, and the Green channel limits. The inputs checked by `_number` allow zero or magnitude \(2^{-120}\) through \(2^{53}\). These are work limits, not chemical applicability ranges.

## OBSERVED • independent controls

The two-second Strang run on the synthetic six-cell system used \(a=10^{-4}\) mol and \(b=5\times10^{-4}\). A degree-19 enclosure had radius about \(6.63\times10^{-6}\) mol. The normalized upper bounds fell from 22.52 to 6.26, 1.65 and 0.459 or less at 1, 2, 4 and 8 steps respectively. Across all attempts the largest absolute local residual was below \(2.2\times10^{-15}\) mol. The independently replayed per-subflow comparisons used #184's \(2\times10^{-10}\) mol acceptance budget. The local audit budget of \(10^{-12}\) mol is a separate cap on each slot residual in this small-system experiment. The underlying solver's scale-aware component verdicts must also pass. Green stress and harmonic residuals are reported separately.

An independent decimal exponential check covers unequal-volume partitioned transport and a fragment-producing first-order reaction with an activity reservoir. Other controls cover null and constant feeds, an inadmissible nonlinear law, unresolved very small inventories, altered budgets, a truncated failed prefix, and a tampered signed transfer smaller than the channel tolerance. The original graph suite also checks component imbalance, Schur reconstruction and a divergence-free forged cycle.

**Next discriminator.** Freeze intermediate observation times, then require interval coverage at every requested time on a separate piecewise-affine schedule that changes the interface topology. The current enclosure has no such scope. No speedup is claimed for exact rational arithmetic.

## Local regression evidence

[Runner summaries](green_tests.json) include test source hashes, JUnit counts, XML hashes, commands and pytest output. Only the short summary is retained for the expected red run. Python 3.12.14 passed 128 tests across the two Green files and four coupled, kernel and reactive grid files. A fresh Python 3.10.22 environment passed the 31 Green tests. Neither run skipped any tests. The two runs overlap. Ruff passed on the seven Python files. Hosted checks, the complete science suite, release and empirical gates require separate evidence.

## Review of the material balance gate

An inert, neutral, single-species compartment with an inventory of `1e-18` mol of X triggers the resolution floor. At `665b7a0df5b37696d3da3f8d0a051f996a675c5f`, replacing the synthetic element label `X` with `charge` caused the global component matrix to drop the element. The sole surviving row held zero net charge. The endpoint passed its material gate and replay even though the elemental check had disappeared. Direct construction with an empty composition had the same effect. This failure concerns the balance gate. The Taylor inequality and the actual endpoint of this inert system remain valid.

- Controls `b8b729980643b1feb6d31451f4536fb8af786646` and `dacadf307a98e9d6b746ec0341d9ea3f17ac5991` exposed the missing refusals. In each red batch one of the failures was an incorrect refusal reason for a stale world label. The positive control keeps distinct synthetic labels `Charge` and `charge2`, a species named `charge`, and the separate signed charge row. It rejects a relabelled millimole receipt.
- At `98e047b05d1eece81c5b7f72d12e4848a71268fc`, [Species and ChemicalSystem](../../../experiments/sandbox_foundation/general_kernel.py) require a nonempty composition with plain string element labels, reserve the exact key `charge`, and compare cached system labels with the live species before integration. The descriptor and digest formats are unchanged.
- The original coupled integrator also accepted post-construction changes to its cached global matrix or reservoir exemptions. In the X example, setting `world._Eg[0, 0] = 0` or `world.reservoir_components = frozenset({"X"})` changed `material_balance_closed` from false to true under the same declaration hash. The recording path reconstructs its own matrix. Commit `bede3b86d990a40b4428dc2e0c881831a13f4d31` tests the original integrator directly. All five cache mutations failed to raise the expected stale-certificate error.
- At `8fcf5b44bd1c0d95ee4e6fc2fe7e58f1fea4034c`, [CoupledWorld](../../../experiments/sandbox_foundation/general_coupled.py) reconstructs the slot map, component labels, element and charge matrix, and reservoir partition before integration. Green uses this same check before recording or replaying an endpoint. The additional matrix takes space proportional to the number of components times the number of slots. This check addresses stale caches at verification time. It provides no protection against concurrent mutation during a solve.

### Source compatibility

Changing both sandbox modules moves the historical XXV open-calcite model identity. For the default arguments of `open_calcite_xxv.model_identity_digest()`, the code closure at `665b7a0` gives `0f89db30b9f161d4174876bc2489152726349ce039bd3c495a40a2bc7b5be3e4` and the closure at `8fcf5b4` gives `6a45572099f0e4c3f0231ba8f0d2021fae515257d31c9fb25fbd15515a6d8a19`. The first value uses `model_identity_digest_for_code` with the two earlier source hashes. Reproduce either on the indicated checkout with

```bash
python -c 'from experiments.sandbox_foundation.open_calcite_xxv import model_identity_digest; print(model_identity_digest())'
```

Keep earlier preregistrations bound to their original source and model parameters. No measurement or holdout verdict was evaluated or transferred by this check.

### Review receipts

At `8fcf5b4`, the [runner summaries](green_tests.json) record 140 passing tests on Python 3.12.14 across all six files in the command above. The 74 Green and kernel cases also passed on 3.10.22, with zero skips on either run. The [six-cell replay](green_endpoint.json) agreed with the earlier receipt in every field except the hashes of `general_kernel.py`, `general_coupled.py` and `green_coupled.py`. The seven Green Python files passed Ruff. The general kernel and coupled files retained their previous five and 22 lint findings respectively. These runs cover the changed paths locally. Hosted science and the complete sandbox suite remain separate checks.
