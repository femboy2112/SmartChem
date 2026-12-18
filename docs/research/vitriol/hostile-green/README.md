# Independent #188 signed-channel check

Evaluated on `7a4067663c30484de78cec9d79084a14e167d770` using CPython
3.12.14 and single-threaded numerical libraries. Run from the checkout root.

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONPATH=.
python docs/research/vitriol/hostile-green/counterflow.py
python -m pytest -q -p no:cacheprovider -rs --tb=short \
  experiments/sandbox_foundation/tests/test_{green_endpoint,principia_green}.py
```

Two vessels have volumes 3 L and 2 L. For one tracer the interfacial
conductance is 3/8 L/s with partition ratio 2. Only the left vessel admits
a first-order change of label. It also exchanges tracer with a 1/4 mol/L
reservoir through a conductance of 3/8 L/s. This is a finite exchange
flux. The right vessel receives 1/64 mol/s. No physical data informed
this synthetic example.

Let l and r be tracer inventories and b the relabeled stock, all in mol.
Time is in seconds. With l(0) = 1/8, r(0) = 1/2, b(0) = 0,

    l' = -l/2 + 3r/8 + 3/32
    r' =  l/8 - 3r/8 + 1/64
    b' =  l/4

The fixed point of the first two equations is (7/24, 5/36). The homogeneous
modes have exponents (−7 ± √13)/16. The control uses 90-digit Decimal
evaluation with coefficients fixed by the initial values and slopes.
Integrating the left modes yields the product inventory and the left
reservoir exchange. The right inventory change less the feed gives net
transfer oriented from left to right. Total inventory closes to 1e-80
in these reference evaluations. Decimal evaluation is a numerical control.

The **first** monolithic run at 2.5 s refused, despite a requested absolute
endpoint tolerance of 1e-9 mol. A separate ledger reconstruction put the
one-step state error at 2.47e-10 mol, above the stricter 2e-10 mol signed
subflow replay check. Two and four steps passed the ledger reconstruction.
The endpoint API aborts at the first refused replay, before state-based
refinement. The refusal is conservative. A future implementation could retain
the failure reason and try finer steps within the original budget.

A follow-up at 1.25 s exercised a passing case under the same gates.
Both the monolithic solve and Strang splitting enclosed the analytic state.
Strang used 1, 2, 4 and 8 steps for an absolute endpoint tolerance of 1e-4 mol.
The monolithic signed-channel order in the [output](counterflow.json) is
reaction, interfacial transfer, reservoir and feed. The transfer was negative.
Changing its sign, swapping the two external channels or changing the partition
in the independently supplied model failed replay. The two existing Green
test modules passed all 43 tests. This evidence concerns fixed affine endpoints
only. Intermediate, switched and empirical accuracy remain separate questions.
