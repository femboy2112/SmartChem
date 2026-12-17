# C · a second formal provider

**Source checkout only.** Start from the repository root. This relation records
a formal addition, chooses a declared orientation and follows the same marked
atoms back through a complete inventory. It has no physical model. A graph
edge carries no information about feasibility, rates or operating conditions.

```sh
python -m experiments.vitriol_provider example > request.json
python -m experiments.vitriol_provider run request.json > record.json
python -m experiments.vitriol_provider replay record.json \
    --pin 46b217a66f033e7a2f528adf86f8d54b56d4d9961d6f7c68ba2d010273e6114e
```

The pin above belongs to the example at
`d948a9afa686ed065eeced13c2cd6983ba0dad8b`. Both input verbs accept `-`
for standard input. Keep a trusted pin separately when identity matters.
Check fresh receipts after a code change. Old receipts remain reproducible
from their exact checkout. The command does no installation, network request
or external execution.

## Try a different question

```python
from experiments import vitriol_provider as vp

request = vp.example()
request["marks"][-1] = "A/R18"     # choose the other declared orientation
record = vp.run(request)
constraint = record["result"]
print(constraint["required"], constraint["frames"])
print(constraint["edges"][1]["configuration_edit"])

# Recover an exact predecessor for this word and the whole terminal stock.
back = vp.run({"schema": vp.SCHEMA, "operation": "decompile",
               "marks": request["marks"], "final": constraint["final"]})
assert back["result"] == constraint

# Look for other words ending at the same joint inventory.
query = {"schema": vp.SCHEMA, "operation": "search", "initial": request["initial"],
         "final": constraint["final"], "depth": 4, "work": 4096}
print(vp.run(query)["result"])
assert vp.run(query, indexed=True) == vp.run(query)

pin = record["verification"]["record_sha256"]    # retain separately before export
restored = vp.replay(vp.decode(vp.encode(record)), expected_sha256=pin)
draft = vp.draft(restored, expected_sha256=pin)
assert draft.model == "NO_MODEL"
```

Water moves are bookkeeping between named locations. For unlabelled water
use `B/water`, `B/move` and `A/R`. To start with water at A, put the water
in A and omit the move. Every prefix must be jointly feasible. Supplying
the same copy to two additions fails. The [scope](SCOPE.md) gives the complete
alphabet, bounds and exclusions frozen at
`2210f4ac6214c19970dc6f21b19a11f63edbe962`.

## Contract and verification

| Capability | Receipt and limits |
| --- | --- |
| Marked identity | The fourteen stock coordinates carry seven distinct isotopic marked keys. A and B share the same molecular keys and have separate material coordinates. E geometry, tetrahedral marks, isotope placement, localized charges, bond orders and explicit hydrogens are checked against a second literal graph specification. Unlabelled atoms have null isotope. Unknown or contradictory required configurations refuse admission. |
| Loss-aware projection | Each node carries the original spelling, the 1.x identity and loss list. The two water spellings collide under that projection. So do the four malate spellings. Never supply stock by the projected key. The 1.x wire and distribution are unchanged. |
| Atom map | Concatenate inputs and outputs separately in listed order. Within each molecule use the node atom array. Both maps are zero-based. Edits give incoming atom indices and old and new bond orders, with 0 for absence. Atoms 3 and 4 lose E geometry and atom 3 acquires an explicitly declared hand on addition. Equivalent hydrogens and substrate ends leave actual lineage ambiguous. One fixed witness per mark. |
| Inventory | Exact molecule counts. Signed change and prefix demand use the research `InventoryInterface`. Every edge also runs backwards and the complete frames are compared. A second signed-counter path checks all withdrawals before adding products. The subtractions include location and isotope. No unseen reservoir. |
| Search | Breadth first by lexicographic mark, depth at most 6 and at most 4096 attempts. Even infeasible marks cost one. Distinct words reaching the same state survive. Empty word included for equal endpoints. `EXHAUSTED` covers the requested depth in this grammar only. `INCOMPLETE` means another attempted mark was denied. A search record retains its bounds. Select one word and recompile it to inspect the maps. |
| Draft | Pinned replay projects one complete route to immutable `history.Inventory` values and proposed `history.ReactionEvent` incidences. Units are molecule copies. All phases remain `UNKNOWN`. An experiment model would need independent material, phase, unit, boundary and law admission. No such admission exists here. |
| Imports | Strict UTF-8 object, at most 1 MiB. Unique keys, integer JSON numbers only, bounded depth and size. Exact request fields per operation. Unknown fields, malformed records, unknown IDs, unsupported marks and out-of-range budgets raise `ValueError` or exit 2 in the CLI. No user-provided polymers, plugins or rules. |
| Trust | Canonical JSON with sorted keys, compact separators and literal UTF-8. The SHA-256 covers `{request,result}` without a newline. The result binds the registered source, maps, declarations and implementation files. Rehashing a mutated result fails direct replay. An entirely different valid request needs an external expected pin to detect substitution. Assume a trusted fresh Python process and source checkout. There is no signature or protection against privileged code replacement. |

For any word let d be the signed prefix change before an event consuming
c and producing p. Exact feasibility requires starting stock at least c−d
componentwise. Maximize this expression over events and zero, updating d
by p−c after each withdrawal. For two blocks with interfaces (r,d) and
(s,e), their ordered composition is (max(r,s−d),d+e). A word's partial
inverse undoes each event in reverse order by first withdrawing p.
These statements require all state affecting applicability to be represented
in the inventory and the fixed relation. They do not infer a reverse mechanism.

The opt-in index memoizes `(event, whole stock) → next stock or miss`
within one request. The same mark and state have the same successor because
there are no ancestor, time, or path-dependent rules. Logical work is
charged before each lookup. Both paths visit identical queue entries in
the same order by induction on the attempted prefix, including the exact
budget boundary. This argument covers neither a different event policy nor
a recursive cache keyed on partial stock.

[Verification record](EVIDENCE.md) · [donor disposition](DONORS.md)
