# Where did the sugar go?

Start with 120 g of sucrose and 50 g of water in the virtual vessel.
Warm it, cool it and separate the two phases. Try predicting when the
crystals will disappear. You can switch to the other vessel and change
what happens to it without losing the first one.

| Step in the model | Dissolved sucrose | Sugar crystals |
|---|---:|---:|
| Start at 20 °C | 101.95 g | 18.05 g |
| Warm to 50 °C | 120 g | 0 g |
| Cool to 10 °C | 95.25 g | 24.75 g |

At 10 °C the table allows 190.5 g of sugar per **100 g of water**.
Half as much water holds half that amount. The liquid can still contain
lots of sugar when all visible crystals are in the second vessel.
Compare the result of adding water before a separation with adding it
to just one fraction afterwards.

**What this means.** The model waits for complete equilibrium at each
selected temperature and assumes perfect separation. Real crystals can
form slowly, syrup can cling to crystals and studies disagree on the
exact solubility. There is no time or energy calculation, no evaporation,
reaction, impurity or handling model, and no independent physical
validation. The digits above show the arithmetic of the selected table.
Experimental uncertainty is unknown.

## Use the same calculation from Python

From the [trusted source checkout](../../../../experiments/vitriol/README.md)
with its dependencies available, try this example.

```python
from experiments.vitriol import core, sugar, world

spec = sugar.example()
spec["steps"] = [
    {"op": "temperature", "value": 50},
    {"op": "temperature", "value": 10},
    {"op": "separate", "keep": "crystals"},
    {"op": "water", "value": 10},
    {"op": "swap"},
    {"op": "temperature", "value": 40},
    {"op": "recombine"},
]
record = sugar.run(spec)
for frame in record["result"]["frames"]:
    print(frame["step"], frame["active"], frame["saved"])
pin = record["verification"]["record_sha256"]
raw = core.encode(record)
assert core.encode(sugar.replay(world.decode(raw), expected_sha256=pin)) == raw
```

Keep the trusted pin separately from the file. A self-hash alone cannot
detect replacement by a different valid experiment. Use the bounded
`world.decode` for untrusted bytes and `sugar.replay` to recompute them.
The model runs without a network connection. Its record binds the input,
the table, the model assumptions, and the source files for this module,
the shared wire and the bounded decoder. It assumes a trusted Python
runtime and fresh imports.

## States, limits and exact accounting

[The implementation](../../../../experiments/vitriol/sugar.py) accepts
`vitriol-sugar/1` with integer `water_g` and `sugar_g` from 0 to 500
each, at least one positive, `temperature_c` in 10, 20, 30, 40, 50, 60,
and a list of 0 to 24 steps. A frame records the initial state and each
successive state. All controls refer to the active vessel.

| Action | Meaning |
|---|---|
| `temperature` | Select another table row as `value` in °C. Dry sugar stays solid. |
| `sugar` or `water` | Add `value` of 1 to 100 whole grams and re-equilibrate. |
| `separate` | Set `keep` to `liquid` or `crystals` for the next active vessel. The other fraction is saved. Both phases must be present and the second vessel free. |
| `swap` | Exchange which fraction is active. Each vessel retains its own temperature and contents. |
| `recombine` | Combine both at the active temperature and make the second vessel available again. An external temperature constraint is assumed. |

Let W be the water mass in grams, S the total sucrose in mg, and k the
tabulated capacity in mg per gram of water. The dissolved mass is
min(S, kW), and the solid mass is the difference from S. Both are
nonnegative. Whole-gram additions and separation of *all* solvent into
the liquid preserve integer W on either branch. Each k is an integer
because the printed table is in tenths of a gram per 100 g of water.
Thus the algorithm needs no rounding of the phase inventories. The
`exact_mg` fields are authoritative. Gram values are display projections.

Splitting places W and the dissolved amount in one vessel and all dry
sucrose in the other. Switching labels preserves each vessel. Temperature
can only move sucrose between phases. Addition is the sole external
source. Recombination sums both stocks before computing a new partition.
The frame-level check sums the displayed exact inventories of **both**
vessels against the initial masses and all preceding external additions.
Every starting mass plus 24 maximal additions is at most 2,900 g per
ingredient. Even the unreduced product kW is at most 8,331,700 mg.
The invariant is specific to this ideal split and whole-gram inputs.

## Source and independent arithmetic

Frederick J. Bates and Associates, *Polarimetry, Saccharimetry and the
Sugars*, US National Bureau of Standards Circular C440 (1942).
[Printed page 676, scan page 700](https://nvlpubs.nist.gov/nistpubs/Legacy/circ/nbscircular440.pdf#page=700),
Table 134 column 3, six [selected rows](criteria.md). The adjacent
Herzfeld column in Table 135 repeats this series. Section XXII.1 on
[printed page 359](https://nvlpubs.nist.gov/nistpubs/Legacy/circ/nbscircular440.pdf#page=383)
discusses slow equilibration and disagreement. Its [reference 1 on p. 365](https://nvlpubs.nist.gov/nistpubs/Legacy/circ/nbscircular440.pdf#page=389)
cites A. Herzfeld (1892), volume 42, p. 232. The digitized circular was
inspected directly. The original 1892 article was not verified. These
table values are model inputs. Neither the repeated column nor any
other entry was treated as a measured holdout.

[Criteria](criteria.md) were frozen at
`f6a941e7dbb5065501ceb4626f392da7d91c66bd` before implementation.
The [initial collection failure](red.txt) at the absent module is
archived. [88 checks](tests.txt) at
`7694c6e4e85373a324225a70d1b93ca7abe9160f` passed on CPython 3.12.14
and 3.10.22 on the same host, including a separate rational-gram state
machine, decimal denominators, exact saturation, noncommuting steps,
signed-zero mutation, substituted pins, closed grammar, depth and budget
controls. The [eight-frame discriminator](probe.py) checks a hand-derived
allocation in each frame. [3.12](probe-12.txt) and [3.10](probe-10.txt)
returned the same transcript and serialized SHA-256. Two retrievals of
the same NIST object returned identical 83,558,692-byte documents.
The optional PDF check pins the scan. Row selection was by direct
visual transcription.

```bash
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
python -m pytest -p no:cacheprovider -q -rs --tb=short experiments/sandbox_foundation/tests/test_vii_sugar.py
python -m docs.research.vitriol.sugar.probe
# Optional documentary replay. Obtain the full C440 PDF from NIST and use its local path.
python -m docs.research.vitriol.sugar.probe --pdf c440.pdf
```
