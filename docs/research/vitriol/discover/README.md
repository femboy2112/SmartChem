# Which paths mention this material?

Try **Water** and pick **Acetic acid** on the input side of one of
the choices. One formal step moves a proton to water. It leaves both
acetate and hydronium. Looking up **Acetate** instead finds the same
step by its output. It must recover the complete input stock, including
the water. The inverse is an accounting check. There is no implied
reaction in reverse, timing, yield or physical mechanism.

**Malate** offers four choices. Compare **(S)-malate** with **(R)-malate**
and then the versions with a labelled oxygen. The two shapes have the
same formula. The declarations trace a chosen oxygen through a particular
map. These are possible graph assignments, with no claim that a label
was observed. **Baking soda** selects sodium bicarbonate. Look up
**Bicarbonate** to see just the ion. **Vinegar** is a mixture. Try
**Acetic acid** for that component. The collection cannot identify
arbitrary chemicals. A name, alias or formula hit selects a local card
and cannot establish the identity of an unknown sample.

## Python

Use an installed [source checkout](../../../../experiments/vitriol/README.md)
from its root.

```python
from experiments.vitriol import discover, core
cards = discover.catalog()["materials"]
asked = {"schema": discover.SCHEMA, "query": "acetate"}
answer = discover.run(asked)
path = answer["result"]["paths"][0]
print(path["inputs"], path["outputs"])
pin = answer["verification"]["record_sha256"]
wire = core.encode(answer)
assert discover.replay(core.decode(wire), expected_sha256=pin) == answer
```

Keep the pin separately. Replaying the file alone does not detect
replacement by another valid request. The [lookup](../../../../experiments/vitriol/discover.py)
compares up to 96 printable characters with the names, aliases, formulas
and literal SMILES in this checkout. Prefix with `name:`, `formula:`
or `smiles:` to constrain a lookup. For instance, `smiles:O` denotes
the water entry, while `formula:O` has no match. Unsupported or ambiguous
queries give no paths. Query text never enters a structure parser. No
structure generalization, automatic loss of an isotope or chemical
search outside this collection takes place.

## Evidence and limits

* [Marked transfers](../../../../experiments/vitriol_marked.py) supply
  three events. [The bridge](../../../../experiments/vitriol/bridge.py)
  supplies the acetic acid event without dosing or running a vessel.
  [Formal additions](../../../../experiments/vitriol_provider.py)
  contribute four events at A. B and the water relocations are outside
  this one-location view. Endpoint membership selects the complete
  incident list in this order. Selection adds no reverse event.
* The proof keeps the provider's raw component order. Concatenate atom
  arrays in input order and separately in output order. A map index is
  zero-based including hydrogen. The field `material` is the shared
  display ID. `id` on a node keeps its original address, including
  location A where applicable. The other native fields and the entire
  stock requirement remain available. Shared water is one card.
* [Predeclared checks](controls.md) at 2f65a1be588d708dc42a65c5d2846ff67f19cb97.
  [The first run](first.txt) incorrectly required raw node equality even
  after adding a presentation ID. We corrected the test to compare every
  original field without that addition and checked each new ID separately.
  [Controls](../../../../experiments/sandbox_foundation/tests/test_vii_discover.py)
  reconstruct explicit-H bond edits, check isotope and charge accounting
  and replay all eight selected possibilities through the native providers.
  This is independent inventory and graph arithmetic over shared declarations.
* [Python 3.12 at 0a331f8](retest.txt) covers 110 cases with the bridge,
  original marked and addition suites. [Python 3.10](python310.txt)
  covers the 48 lookup cases. Neither result has skips.

```bash
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
python -m pytest -q -rs -p no:cacheprovider --tb=short \
    experiments/sandbox_foundation/tests/test_vii_discover.py \
    experiments/sandbox_foundation/tests/test_vii_bridge.py \
    tests/test_vii_provider.py tests/test_vitriol_marked.py
```

## What would I need for the whole path?

Use [the connected inventory planner](../../../../experiments/vitriol/discover_plan.py)
to carry the other materials along. Try following the hydronium from the
acetic acid entry to a path that returns water. Then choose one of the
malate drawings involving that water. The extra bicarbonate and fumarate
must already be available. A selected product is a focus for the next
question, while the accounting includes all coproducts.

```python
from experiments.vitriol import discover_plan

spec = {
    "schema": "vitriol-discover-plan/1",
    "start": "acetic_acid",
    "direction": "from",
    "steps": [
        {"path": "vitriol-bridge/1/transfer", "next": "hydronium"},
        {"path": "smartchem.research/proton-transfer-v1/accept", "next": "water"},
        {"path": "vitriol-formal/1/A/R", "next": "R"},
    ],
}
result = discover_plan.run(spec)
print(result["result"]["required"])
print(result["result"]["frames"])
pin = result["verification"]["record_sha256"]
assert discover_plan.replay(result, expected_sha256=pin) == result
```

One formal copy each of acetic acid, water, bicarbonate and fumarate is
necessary and sufficient **for this word under the stated assumptions**.
The final copies are acetate, carbonic acid and (R)-malate. Starting at
`R` with direction `into`, choose the same path IDs in reverse order and
follow `water`, `hydronium`, then `acetic_acid`. The two questions
have different record pins and the same chronological inventory.
The flag `reversible: false` in a path means no reverse transformation
is offered. Physical reversibility is unknown.

### Boundary and proof

This is one new formal ledger with unknown phase and a single location.
It embeds closed-stock transfers and just the compartment A chemical
events of the addition table. It cannot import a physical vessel,
connect compartments, relocate a water molecule from B or identify an
ion with its salt. The model assumes all materials are co-located in this
ledger. Each provider keeps its own original address in the witness.
Before composing, the planner rechecks the shared graph spellings,
explicit atoms, bonds, isotope, charge, tetrahedral declarations, bond
directions and marked identity. Different material IDs cannot alias the
same ledger coordinate. Distinct occurrences retain their own ordered
stock changes. The outputs do not trace an individual atom through
identical copies across steps.

For event i, let aᵢ be its input vector and dᵢ its output minus input.
An initial stock x can supply the event exactly when
\(x + \sum_{j<i} d_j \geq a_i\), component by component. The
[ordered interface](../../../../experiments/principia/history_interface.py)
takes the componentwise maximum of zero and all these lower bounds.
Induction on the prefixes then gives an executable history in this
finite relation. Every executable initial stock must meet those same
bounds. Each event replays forward and back on the **complete** inventory
via [the incidence functions](../../../../experiments/principia/history.py).
The result's `shortage_step` gives the first failing step, numbered from
one, after taking one copy of the indicated material out of the minimum.
Supply counts are integer molecule copies. There is no conversion to
a physical dose, time, rate or measured result.

### Independent arithmetic

[Acceptance criteria](plan-controls.md) at
b843331cf084f0a1322b0beab917e6ddb830340a. The
[27 plan tests](plan-first.txt) include every pair of eight choices,
the six connected pairs in both traversal directions, counterexamples
for isotope, stereochemistry and phase substitutions, repeated loans
and rehashed tampering. [Combined Python 3.10](plan310.txt) includes
both new modules. [Combined Python 3.12](combined.txt) adds native
provider, history and interface regressions. These counts overlap.

```bash
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
python -m pytest -q -rs -p no:cacheprovider --tb=short \
    experiments/sandbox_foundation/tests/test_vii_{discover,discover_plan,bridge}.py \
    tests/test_{vitriol_marked,vii_provider,principia_history,principia_history_interface}.py
PYTHONPATH=. python docs/research/vitriol/discover/word-audit.py > audit.json
```

The [word audit](word-audit.py) at
714ce5908bebd9bc5bad25b62c6e788760329c13 binds the eight IDs to an
independently written directed incidence table. It forms extensions by
intersecting consecutive output and input sets. For lengths one through
eight, the [raw results](word-audit.json) cover **8, 6, 10, 12, 20, 24,
40 and 48** chronological words. For each, one representative forward
query agreed on every frame, initial demand, final count and shortage step
with a second calculation that paid for inputs from earlier unused output
first and added each missing copy to all preceding stocks. The controls
cover the 168 connected words in this specific relation. They do not
enumerate every way of clicking through the cards or every possible
chemical transformation. On this shared host, the median plan call took
0.303 s and the maximum 1.025 s rounded up, excluding initial card lookup.
These are observations for this build only.
