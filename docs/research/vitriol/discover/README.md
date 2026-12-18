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
