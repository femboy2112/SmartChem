# Operation XXVI frontier receipts

## REACH

**Observed live recognition defect in released v1.6.0.** A public recompile request with explicit precursor stock emits all three masked-carbonyl witnesses from the XXVI corpus. The released recognition oracle calls them etherifications. The linear response labels each `REACTION_VOUCHED`. The XXVI repair already on main preserves their structural candidates and gives each `FORMAL_CANDIDATE` with a reaction-type blocker. The convergent dossiers replay the same change in per-step recognition. Combined bench fit was UNKNOWN and admission was empty for all six masked witnesses in both runs.

| Existing fixture | v1.6.0 linear | Dossier baseline linear | Released / dossier DAG recognition |
|---|---|---|---|
| Dimethoxymethane | REACTION_VOUCHED | FORMAL_CANDIDATE | etherification / abstain |
| Acetaldehyde dimethyl acetal | REACTION_VOUCHED | FORMAL_CANDIDATE | etherification / abstain |
| Trimethyl orthoformate | REACTION_VOUCHED | FORMAL_CANDIDATE | etherification / abstain |
| Diethyl ether | REACTION_VOUCHED | REACTION_VOUCHED | etherification / etherification |
| Methoxyethane | REACTION_VOUCHED | REACTION_VOUCHED | etherification / etherification |
| 1,2-Dimethoxyethane | REACTION_VOUCHED | REACTION_VOUCHED | etherification / etherification |

The bounded search used each public capped-scission grammar, water as formal helper, depth 1, at most 100 returned candidates, and 20,000 cut work units per node. The 240-minute process-query ceiling enables ranked DAG replay and leaves unsupported process fit UNKNOWN. The independent probe deletes a bridge in the literal graph and caps its carbon and oxygen sides separately. It compares both products to the stock graphs, checks the extra O/N on the carbon, and compares the public replay's full ordered route digest against the dossier. Its cut check uses neither the capped-scission generator nor the ether census.

Each revision ran 28 requests. All ordered candidate digest lists, request digests, full logical search receipts and admission lists were equal across revisions. Exactly three result digests changed, each a targeted linear readiness demotion. Stockless linear dimethoxymethane gave zero candidates with a complete receipt. A cut budget of one produced a cut-truncation receipt in both topologies. For the same masked witnesses with default stock and depth one, all six requests returned zero candidates with depth truncation. This keeps deeper and wider default-stock reachability open. Candidate existence under the bounded public request settles the XXVI emitted-recognition question. Experimental feasibility and any release decision remain separate.

| Run input | Commit | SHA-256 of probe stdout |
|---|---|---|
| Released v1.6.0 | `ac8bdde03893da8522efba04929da3fe29aa62a1` | `a4dacde6117f6e3decd349c5382c2a9c63b8050a0fe30c22f74dc3f61519aeb3` |
| Dossier baseline | `68d35dc0f7a13a70a46516d94a8260123aa41f17` | `b5a88eaf25afe1a0d4155d3b0cfa3ea37b37e97e4bb6baccc08aef9bf29186f4` |

Reproduce from the execution checkout with a shared interpreter containing SmartChem's dependencies. The script records the Git revision of the package it actually imports.

```bash
git worktree add --detach ../reach-release v1.6.0
git worktree add --detach ../reach-dossier 68d35dc0f7a13a70a46516d94a8260123aa41f17
research_checkout="$PWD"
for reach_checkout in ../reach-release ../reach-dossier
do
    (cd "$reach_checkout" && PYTHONPATH=. "$research_checkout/.venv/bin/python" \
        "$research_checkout/experiments/principia_reach_xxvi.py") > "$reach_checkout.json"
done
sha256sum ../reach-release.json ../reach-dossier.json
```

## ADV-2

**Observed and repaired another live recognition defect.** The former oxoacid ester predicate asked whether the candidate bond joined O to N/P with two nearby oxygens and at least one oxo. It accepted a carbon of any valence and functional class on the O end. A mixed acyl phosphate consequently passed exact capped-scission reconstruction and received an alkyl-ester label via the public linear API, with a complete candidate receipt. On the same request, the repaired classifier keeps the exact candidate digest `f5ae91b43b08478dcf47924d60c358545787e9cdeef3d6ff0d4aaef3ff299513` and demotes its readiness. The genuine ethyl phosphate control remains vouched. This recognition probe asked no process-fit question.

Both cases still emit response schema `v1alpha18`. A separate canonical-load run pinned the request and required re-execution. The repaired payload and both versions of the positive control loaded successfully. The old affected payload was refused because its carried readiness exceeded the evidence re-derived by the current oracle. This is the existing stale-readiness verification rule applied to a corrected classification.

At an allowed cut the bridging oxygen has one single bond to the oxoacid centre and one to a saturated tetravalent carbon. That carbon's other neighbours are C/H. The admissible centre has the nitrate or orthophosphate-type O-only bond list. These constraints are necessary for the declared local alkyl ester model. Cutting that very bond and matching the entire precursor multiset is required in addition. A mixed acyl phosphate fails at its carbonyl carbon even on a phosphorus that already has a valid alkoxy substituent. A phosphonate fails at its direct P–C bond. An under-valenced carbon and a masked-carbonyl carbon fail their corresponding local checks. The reaction shape accounts for exactly one coproduct water. Both existing nitrate representations remain eligible under the local bond-order rule.

The untouched baseline returned 8 failures and 11 passes on the 19 selective ADV-2 cases. Six direct class counterexamples, one water-spectator mutation, and one public replay exposed the defect. Direct controls use independent structural class labels and repeat with a borrowed Diels–Alder centre. The activated-acyl controls included mixed anhydrides and an oxime, with ordinary O/N acylation as positives. The sulfonate controls included mixed anhydride and aryl negatives and a genuine ester with a spectator linkage. No new false-vouch was observed in the activated-acyl and sulfonate controls. The baseline and fixed runs use the repository's batched runner.

The repaired branch passed 201 tests across 11 files in three sequential batches. This includes the existing R58 frozen hash, oracle cohorts, v1.0 compatibility, public contract, service and affordability wire. Ruff passes the two new Python files. The legacy oracle module has the same 38 Ruff diagnostics before and after this change.

```bash
PY=.venv/bin/python CHUNK_SIZE=4 scripts/run_suite.sh \
    tests/test_principia_reach_xxvi.py tests/test_oxoacid_ester_111.py \
    tests/test_activated_acyl_transfer_110.py tests/test_sulfonate_ester_transfer_111.py \
    tests/test_etherification_acetal_false_vouch_xxvi.py tests/test_poor_man_reaction_type_oracle.py \
    tests/test_poor_man_span_local_recognizer.py tests/test_v1_0_compatibility.py \
    tests/test_v1_0_public_contract.py tests/test_affordability_wire.py tests/test_service.py
```

The aryl and phosphonate cases are coverage boundaries of this existing alkyl-nitrate/phosphate label. The local graph test cannot establish a remote atom's electronic state, speciation, experimental yield, or usable process conditions. The legacy resonance identity remains at the replay boundary. Where that identity collapses distinct constitutions, exact multiset equality in the projected representation still needs a finer carrier and independent checks before broader recognition.

The next discriminating test is a preregistered holdout crossing centre type, remote spectator dependence and both accepted nitrate drawings with the narrower marked IdentityPolicy. Compare witnessed precursor graphs before legacy normalization against transported recognition with unchanged candidate order and search work.
