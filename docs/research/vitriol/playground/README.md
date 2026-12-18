# Simple mode · What if I…?

Open **Simple mode** in the workbench or go straight to
[the Playground](http://127.0.0.1:8765/play). **Full lab** opens a
separate tab, so you can go deeper without losing the glass on this page.

On Linux with Python 3.12 and venv installed, open a terminal in the
extracted SmartChem folder. From a trusted copy run

```bash
bash play.sh
```

Click the **Simple mode** link printed in the terminal. Leave the terminal
open while you play and press **Ctrl+C** to stop. The first start installs
dependencies in a private folder and may need a download. Later starts
reuse it. [Launch checks](launch/README.md) cover both starts.

For manual setup from the source root, use Python 3.12.

```bash
python3.12 -m venv .venv
. .venv/bin/activate
python -m pip install -e .
python -m experiments.vitriol serve
```

Prefer to start halfway through? **Open file** loads any of the
[three saved experiments](examples/README.md) in this folder.
The [optional Linux setting](../play_speed/loopback.md) can speed up
repeated clicks at the cost of a second process.

## Make the crystals disappear

![One glass, the contents and things to try](start.png)

1. Choose **Keep for comparison**. You have 50 g of water and 120 g of
   sugar. At 20 °C the model leaves 18.05 g of solid sugar.
2. Click **Warm up** to select 50 °C. All the sugar now fits in the
   water. The gold pieces are gone. Where did the sugar go? Read the
   dissolved amount before your next move.
3. **Cool down** to 10 °C. The model gives 24.75 g of crystals. Choose
   **Take liquid**. The crystals stay in the second glass.
4. **Switch glasses**, add **10 g** of **water** to those crystals and
   choose **Mix back**. There are now 5.7 g of crystals. The comparison
   reminds you that the amount of water changed too.
5. Return to the warm step and try adding sugar instead. Earlier paths
   stay in this tab, up to six. Choose **Save file** to keep one before
   closing the tab. **Open file** rechecks the selected record.

[See both portions on a phone](separated-phone.png).
The picture is a sketch. Read the numbers for the quantities.
[How is this calculated?](../sugar/README.md) leads to the discrete
solubility table and the integer milligram balance. This assumes
equilibrium, no evaporation and perfect separation. It tells you neither
the waiting time nor the energy needed. A dry portion warmed in this
range stays solid. Adding water to it can dissolve some of the sugar.

## Start with a molecule

**Explore paths** accepts a name from the collection, a formula or
one of the listed structure spellings. **Surprise me** selects another
entry from the same collection. Try these questions.

* **What does this formula contain?** Enter `C6H12O6`. You can count
  six carbon, twelve hydrogen and six oxygen atoms without identifying
  a structure. Several different sugars share those counts. The optional
  molar mass is approximate. Case matters. `Co` and `CO` give different
  elements. `formula:O` gives oxygen, while `smiles:O` names water in the
  supported structure notation.
* **Why are there several malates?** Search for `malate`. Pick a
  specific handedness and isotope label to see its formal inputs.
* **Where do the partners come from?** Search for `Acetic acid`.
  Choose **Hydronium** in a product position, then **Carbonic acid**.
  The first link supplies the hydronium used by the second. The path
  keeps acetate on the product side and requires bicarbonate and water
  in addition to the acid. Starting at carbonic acid and asking
  **What leads to it?** walks the same drawing backwards.
* **What happens when I heat it?** Choose that question for a material
  without a heating model. The Playground explains the limit. Where a
  different experiment is available, the link opens its own starting
  conditions in the full lab. No hypothetical product becomes stock
  or supplies a physical rate.

![Two complete formal steps with starting and ending inventories](equations/chain.png)

Try **Water** and choose **¹³C-lactate**. The water takes a proton
and becomes hydronium in this drawing. [See the full equation](equations/README.md)
to find where the atoms of lactate come from.

The [material collection and path checks](../discover/README.md)
verify a chosen sequence of at most eight links. This checks atom
identity, formal edits and molecule counts in one hypothetical stock.
It cannot establish a synthesis method, feasibility, kinetics or a
safe real-world procedure. Following an input backwards finds its
prerequisites. It makes no assertion of physical reversibility.
**Where did the atoms go?** reveals the formal map. The browsing
trail only remembers names. **My path** is the checked sequence.

## Use the same calculation in Python or the terminal

```python
from experiments.vitriol import discover, sugar

spec = sugar.example()
spec["steps"] = [{"op": "temperature", "value": 50},
                 {"op": "temperature", "value": 10},
                 {"op": "separate", "keep": "liquid"}]
record = sugar.run(spec)
print(record["result"]["frames"][-1])
pin = record["verification"]["record_sha256"]
assert sugar.replay(record, expected_sha256=pin) == record
print(discover.run({"schema": "vitriol-discover/1", "query": "H2O"})["result"]["matches"])
```

```bash
python -m experiments.vitriol play-catalog
echo '{"schema":"vitriol-sugar/1","water_g":50,"sugar_g":120,"temperature_c":20,"steps":[]}' |
  python -m experiments.vitriol sugar-run - > glass.json
python -m experiments.vitriol sugar-replay glass.json | cmp - glass.json
echo '{"schema":"vitriol-discover/1","query":"malate"}' |
  python -m experiments.vitriol discover-run -
```

For a saved two-link file use `python -m experiments.vitriol plan-replay path.json`.
For a lookup use `discover-replay`. Replay commands accept `--pin`
with an externally retained SHA-256. The browser regenerates and
checks the contents. A matching self-hash alone cannot authenticate
the origin of a replacement file. Historical replay needs the same
source and compatible runtime. No imported code executes.

## Evidence and limitations

[Acceptance controls](acceptance.md) at the selective base
672e526fa5c6c5d5863ef50ad3744aafbb586b77. The [first test client](play-first.log)
used an evaluation helper blocked by the page’s Content Security Policy.
The client now waits on an accessibility-safe inert state without
weakening the policy. The [second run](play-second.log) passed before
formula integration. [Chromium](play-final.log) at
7d2df3f8126c8e6900fc3b2e26a33495a19c47ef covers the composition fallback
and both multi-step directions. [260 focused tests](play-regress.log)
at 9ae08af791fca88c52bea24a415c6732e88fbff5 include real HTTP, CLI,
duplicate keys, incorrect trusted pins and rehashed false claims.
Both sets are for the selective workbench branch. The later integrated
checkout has its own source pins. The table and formula controls are
reference lookups, with no independent empirical qualification.

```bash
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
python -m pytest -q experiments/sandbox_foundation/tests/test_vii_{sugar,discover,discover_plan,formula_card,playground}.py
python -m experiments.vitriol.play_e2e --screenshots captures
```

The last command requires Playwright and Chromium on PATH.

### Element symbols and names

Try `CH3COOH`, then change the first `O` to lowercase in `CH3CoOH`.
The second spelling contains cobalt. It shows an atom count and clears
the acid's paths. This example illustrates the parser and makes no claim
about the existence of that compound. Element symbols are case-sensitive,
even in condensed formulas. Ordinary names like `Water` and `water` still
match the same card. Use `formula:` for a formula and `name:` for a name.

[18 discriminators](alias-red.log) failed against the earlier 7e4aa75,
including inappropriate matches, missing formula recognition and the
wrong match category. At 7dcfbd497ea8fb669ba8efe9ff84e327495ae469,
[all 278 targeted tests](alias-test.log) passed. The discovery source
pin changed. Keep old records together with their original software.
Recheck the query under the corrected lookup before relying on a match.
