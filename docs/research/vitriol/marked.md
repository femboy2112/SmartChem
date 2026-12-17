# V1 marked compiler research slice

**Source-only, unreleased.** Start in a checkout with the normal development dependencies. No hardware, network request, practical procedure or physical prediction is involved.

```python
from experiments import vitriol_marked as marked

stock = {"acid": 1, "water": 1, "bicarbonate": 1}
target = {"lactate": 1, "water": 1, "carbonic": 1}
options = dict(depth=3, work=100)
answer = marked.search(stock, target, **options)
assert marked.verify_search(answer, stock, target, **options)
assert answer.routes == (("direct",), ("donate", "accept"))
for word in answer.routes:
    record = marked.decompile(target, word)
    assert record == marked.recompile(stock, word)
    assert marked.verify(record, initial=stock, marks=word)
    print(word, record["required"], record["receipt_digest"])
```

## What this checks

One closed provider describes formal O–H transfers among six declared species. The two words above have identical net change. The relay needs a water molecule in stock before its first edge, even though that water cancels in the net equation. The direct edge needs no water. Omitting water thus invalidates one witness while preserving the other. Here charge sums to −1 throughout. This abstract stock is **not** a neutral physical compartment. The spelling picks one localized bicarbonate graph. Symmetry-related H atoms admit multiple possible maps. Each candidate specifies one witness without inferring which H moves in nature.

For each side, concatenate the two nodes' atom lists in the order shown on the edge, with explicit H included. Each zero-based source index maps to the output index in `atom_map`. `charge_shifts` and the old/new bond edits use source indices. Replay checks bijection, element, isotope, local charge, two exact O–H edits and retained tetrahedral orientation under the mapped ligand permutation. The policy refuses unresolved markers. The extension resolves hydronium with two identical terminal H ligands by the exact transposition symmetry of those leaves. Three distinct H isotope declarations stay unresolved. The source digest binds the closed rules, spellings, mapped events and local implementation files. The caller supplies expected stock and ordered marks separately to verify a record. This is replay against trusted source code, without cryptographic identity or a third-party signature.

Every inventory in this example uses a single abstract compartment and unknown phase. The full final multiset, including coproducts, is required to invert a known word. The reciprocal map undoes the formal incidence step on its domain. Every intermediate frame must agree in both directions, and the compositional minimum-input/net-change interface must reproduce the endpoint. Whole-history verification on projected reports is also available in `experiments.principia.history`. That generic primitive takes an externally trusted source relation. A callback or a conservation check alone carries no chemical authority.

`search` enumerates ordered words breadth first in registry order. The limits are depth 0–8, 0–10,000 attempted edges and at most 10,000 initial or final molecular copies. Work counts attempts including missing stock, with setup outside this count. `verify_search` derives the exact ordered prefix and stop status layer by layer using the separate integer balance implementation. Even equal endpoints at different caps have distinct request digests. `EXHAUSTED` is relative to the declared depth and alphabet. `INCOMPLETE` may omit valid words. Out-of-contract requests raise `ValueError`.

## Pins and evidence

| Pin | Scope |
|---|---|
| `b4209dd4e2e71fa907e9037be2da56263d3ff11c` | Main baseline |
| [#184](https://github.com/femboy2112/SmartChem/pull/184) at `a3cdb09b9f83c7cf1529879c00e2a466428a2030` → `1afb51fe01d2d0236ddce87a1f4c21a282e634fb` | Carrier, history, history interface, recognizer probe and tests moved to the source-only experiments tree. Module-qualified dataclass digests are specific to this port. |
| `3f863480153e3e1a473d3cb868f68c93374ed976` | Research marked identity v2alpha2, proton transfer, search, controls. [Raw targeted run and history probes](marked.txt). |
| `2abc2c4cf501a4b56ac8c65e51dd4f1ce0d1de05` | Frozen optional RDKit reference and corpus before first comparison. [Raw rerun](marked-reference.json). |

Reproduce from the repository root with the development interpreter. The final command also requires the depiction extra (`rdkit==2026.09.3` in this run).

```bash
ruff check experiments/principia/{__init__,carrier,history,history_interface}.py experiments/principia_history.py experiments/vitriol_{marked,identity_reference}.py tests/test_principia_{carrier,history,history_interface}.py tests/test_vitriol_marked.py
python -m pytest -q -rs tests/test_principia_{carrier,history,history_interface}.py tests/test_vitriol_marked.py tests/test_cot_identity_168_xxvi.py tests/test_stereo_search_identity_130_xxvi.py tests/test_configuration_identity.py tests/test_identity.py tests/test_resonance_identity.py
python -m experiments.principia_history
for seed in 0 912
do
  PYTHONHASHSEED=$seed python - <<'PY'
import os
from experiments.vitriol_marked import demo, search, verify_search
r = demo()
print("PYTHONHASHSEED", os.environ["PYTHONHASHSEED"])
print(r["source_digest"], r["receipt_digest"])
result = search(r["initial"], r["final"], depth=3, work=100)
print(result)
print("verify_search", verify_search(result, r["initial"], r["final"], depth=3, work=100))
PY
done
python -m experiments.vitriol_identity_reference
```

Observed 112 targeted tests passing with no skips on Python 3.12.14. Initial red controls failed on absent modules. One subsequent test wrongly required whole-result equality across different work caps. The corrected control checks equal ordered content and distinct bound request digests, with every smaller cap retained. On both hash seeds the relay digest agreed and both witnesses were found after 12 attempts at depth 3. The independent RDKit comparison matched the full pairwise equivalence partition in each of six finite cohorts, three omitted configuration sites and the six explicit-H node graphs. It shares input spellings and is solely structural corroboration.

This slice leaves the 1.x identity, wire, search and artifacts untouched. The V2 policy has limited aromatic and stereochemical scope. There is no general V2 wire decoder, release-grade provider registry or broad reaction coverage. #105, #130 and #168 remain open for the released path. Next test a second independently mapped provider that changes a declared stereocentre, with held-out inversions and withheld marks, before admitting any such transformations.

## Adversarial source check after initial review

At `34b9ce187df862457a31cbfc7104e5d0b1a81b7d` a caller could use
`replace(parse_marked_smiles("O"), source_smiles="C")` to satisfy a water request
while projecting the same object to methane. Conflicting duplicate tetrahedral
marks could also overwrite each other. These involved caller-constructed Python
objects. The closed provider rebuilds its candidates from the local registry.

At `f5b77020dc2f585c25fe3b125a3d99f12f00970d`, identity, inventory lot intake,
migration and graph transport check the typed declaration against a fresh parse
before normalization. Provider-built disjoint unions use the raw edit check only
after all four individual graphs pass source checks. Configuration transport
remains a separate provider obligation. The three new controls failed on the
original code and passed after repair. [Focused receipts](marked-source-check.txt)
record 115 V1 passes and a separate scratch integration with 48 V4 passes, no skips.
The RDKit comparison above changed only its implementation-bound source digest.
The old demonstration record now fails verification by design. Recompile from
the expected stock and ordered marks to obtain a current research receipt.

```bash
PY=/workspace/venv/bin/python scripts/run_suite.sh tests/test_principia_{carrier,history,history_interface}.py tests/test_vitriol_marked.py tests/test_cot_identity_168_xxvi.py tests/test_stereo_search_identity_130_xxvi.py tests/test_configuration_identity.py tests/test_identity.py tests/test_resonance_identity.py
# On an integration tree containing the V4 files pinned in the receipt
PY=/workspace/venv/bin/python scripts/run_suite.sh tests/test_principia_{event_rank,history_capsule,observation}.py tests/test_vitriol_{index,marked_index}.py
```

## Review on the 1.6.1 production base

Source `ebf807bc77bc71260221dd302758aeb73775b543` includes the
loaded-file drift control from #194 on top of
`14dfec86a3f03237e134d2152019f32fb39e3f79`. If provider files change
after import, generating a new implementation-bound receipt now fails.
Restart from a clean checkout before issuing fresh receipts.

The same [focused suite](marked161.txt) passed 116 tests without skips.
The [RDKit check](marked161-reference.json) retained the same six cohorts
and 1,273 within-cohort pair comparisons. Only the source digest changed.
[History results](marked161-history.txt) use modeled events.
These structural controls establish no physical rates or feasibility.
The released package and its wire format are unchanged by this branch.
