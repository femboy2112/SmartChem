# Principia residual review

[Read-only comparison](donor.py) and [raw results](donor.json) use #183
`68d35dc0f7a13a70a46516d94a8260123aa41f17` as the design packet and #184
`a3cdb09b9f83c7cf1529879c00e2a466428a2030` as the execution packet.
The other three coordinates in the JSON are the #187 merged base and
the charter's observed #188 and #190 candidates. This comparison concerns
the contents of those git objects, irrespective of PR disposition.

```sh
python docs/research/vitriol/provider/donor.py
# Separately, in a clean detached checkout of a3cdb09
PYTHONDONTWRITEBYTECODE=1 python -m pytest -p no:cacheprovider -q \
    tests/test_principia_*.py experiments/sandbox_foundation/tests/test_principia_green.py
```

[The isolated rerun](donor-tests.txt) passed 96 tests. The AST audit enumerates
changed Python files outside docs from #183 to #184, accounts for module moves
and compares same-named top-level classes and functions in the first matching
candidate. It excludes imports and module constants, so it locates residuals
without asserting semantic equivalence. Retain the original design proofs,
probe fixtures and historical measurements at their source pins.

| Work | Disposition |
| --- | --- |
| Carrier, history, interfaces and XXVI reach | #187 has research ports, including stricter source reparse and local edit checks. Keep the later identity namespace. No second production copy. |
| Recognition | 1.6.1 includes stronger local controls. Replacing the six changed recognition definitions from #184 would discard checks at the current base. |
| Green | #188 contains the residual module and probe plus a revised coupled ledger. Verify that candidate with the integrated kernel. |
| Compression, observer, quotient and event rank | #190 contains the research ports and changed capsule and observer definitions. Its marked suffix recurrence is separate from production event enumeration. |
| Outstanding cache | #184's `smartchem/experiment/event_cache.py`, `experiments/principia_event_cache.py` and `tests/test_principia_event_cache.py` are absent at those candidate coordinates. The corresponding `search_event_routes` and `EnumerationCache` hooks differ. Preserve that evidence. Require separate work-budget, authorization, literal output and retention probes before any production changes. |

This slice leaves #183 and #184 available for review. The new provider's
private one-request transition cache shares no mutable state with any of them.
