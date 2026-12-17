# V0 bounded recognition checks

These are local observations on source checkouts. The public REACH counterexamples meet the reachability condition in [the XXVI handoff](../../OPERATION_XXVI_HANDOFF.md). Package, hosted CI, post-merge and release decisions remain separate.

## Findings

[REACH](reach.json) compares 28 depth-one requests on each of five revisions. Its first two runs are v1.6.0 and the main baseline. On explicit stock the release called three masked-carbonyl events etherifications, with linear readiness `REACTION_VOUCHED`. Main emits the same candidates and demotes them to `FORMAL_CANDIDATE`. Both grammars change per-step recognition. Only the three linear result digests change. Every request digest, ordered candidate list, search receipt and admission list agrees. The other three revisions reproduce all 28 main rows. Neither version admitted a masked witness. A one-cut budget truncates the search. The absence of a default-stock witness at this depth leaves deeper search unresolved.

[Wire checks](wire.json) compare six public linear requests on v1.6.0 and the combined code proposal, both still version-stamped 1.6.0. The loader pins the semantic request, requires canonical transport and re-executes. It accepts all six fresh answers. The two released positive answers load unchanged. The ether search is depth-limited, as recorded after the initial completeness assertion exposed this fixture's partial status. The four stale positive answers are refused on re-derived readiness. All six preserve the compilation IR, request and route identities. A version bump separately changes result digests under [COMPATIBILITY §2.2](../../../../COMPATIBILITY.md).

* Main already contains the XXVI acetal correction. PR #184 commit `1020406b407abcae26d4d9514632a9ea9b66a1a2` supplied the isolated probe, tests and alkyl oxoacid predicate. Its cut-local constraint excludes mixed acyl phosphates even with another genuine alkyl linkage.
* On that predicate an O–Z cut plus an O–H cut can also produce an O–O and a Z–H cap, conserving valence without supplying the declared alcohol and acid. `a3c1b2f83d8e9ac29df604e4afcb9fa0b3c0054c` checks the freshly reconstructed bond pairs and water graph. `b3707e77b511d4da8b5d82431e68b2d60555c4cc` adds changelog and test import formatting.
* The follow-up `3afcc44b93fa1d68f04e37c68671ea5894c87fe4` tests forged H–H–O graphs on hand-built steps. Five other condensations had accepted this malformed path by formula alone. Acyl, ether and N-alkyl predicates retain their net-water rule, including genuine unchanged water. Imine, oxoacid and lactone retain strict arity. Feasibility and mediated chemistry keep their existing predicates.
* `ba8a0bb30fe6025c87c815ae866c67a97e42eb36` addresses another public false positive, a terminal singly bonded oxygen on neutral phosphate. The upper bound alone also missed undercoordinated carbons at spectator sites. The oxoacid predicate now requires explicit supported valences except for a paired N(4) and terminal O(1) with an oxo bond on that N. Controls include both nitrate drawings and remote nitrate and nitro spectators.

The REACH graph cut check is independent of the production cutter but shares the graph parser and canonicalizer. The fresh cap orientations are hand-labeled controls. These checks establish regression behavior on a finite corpus. Charge-losing and implicit-H representations outside the declared valence rule can lose recognition. Valence-normal radicals, localized charges, resonance collisions and stereo remain limited by V1. No physical feasibility, yield, mechanism, or global absence of false positives follows.

## Reproduction

CPython 3.12.14, NumPy 2.5.5, SciPy 1.18.1, pytest 9.2.0, Hypothesis 6.177.1 on the cloud CPU. Use fresh sibling checkouts at the five exact SHAs in `reach.json`, in order. Run from a checkout containing this folder and set `PY` to an absolute interpreter path. All snapshot files are generated locally.

```bash
set -eu
evidence="$PWD/docs/research/vitriol/v0"
probe="$PWD/../combined/experiments/principia_reach_xxvi.py"
scratch="$(mktemp -d)"
export PYTHONPATH=. OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
for side in release baseline donor initial combined
do
    (cd "../$side" && "$PY" "$probe") > "$scratch/$side.json"
done
"$PY" "$evidence/compare_reach.py" "$scratch"/{release,baseline,donor,initial,combined}.json > "$scratch/reach.json"
diff -u "$evidence/reach.json" "$scratch/reach.json"
for side in release combined
do
    (cd "../$side" && "$PY" "$evidence/cross_revision.py") > "$scratch/$side.wire"
done
(cd ../combined && "$PY" "$evidence/cross_revision.py" "$scratch/release.wire" "$scratch/combined.wire") > "$scratch/wire.json"
diff -u "$evidence/wire.json" "$scratch/wire.json"
(cd ../combined && PY="$PY" CHUNK_SIZE=4 scripts/run_suite.sh \
  tests/test_oxoacid_valence.py tests/test_oxoacid_orientation.py \
  tests/test_oxoacid_ester_111.py tests/test_principia_reach_xxvi.py \
  tests/test_condensation_water.py tests/test_v1_0_compatibility.py tests/test_v1_0_public_contract.py)
```

[Focused runner](focused.txt) passed 80/80 without skips on the combined source. This includes v0.8 read-only and 0.9.5 verification. Use `python -m pytest -q --tb=short` with the following test files copied into a disposable checkout for each pre-fix run. Each failure receipt carries the original stdout split into lines with terminators, and a SHA-256 over the joined UTF-8 bytes. Counts overlap.

| Production source | Test files in tests/ | Observed failures | Observed passes |
|---|---|---:|---:|
| Main baseline | [test_oxoacid_orientation.py and test_principia_reach_xxvi.py](red-main.json) | 14 | 22 |
| Main plus #184 oracle | [test_oxoacid_orientation.py](red-principia.json) | 6 | 1 |
| b3707e7 | [test_condensation_water.py](red-water.json) | 5 | 1 |
| 3afcc44 | [test_oxoacid_valence.py](red-valence.json) | 4 | 5 |

[Initial cohort](initial.txt) passed 208/208 without skips. Production code was `a3c1b2f` throughout. During that run `b3707e7` only changed a test import and the changelog. This earlier result excludes both follow-up corrections.

```bash
(cd ../initial && PY="$PY" CHUNK_SIZE=4 scripts/run_suite.sh \
  tests/test_oxoacid_orientation.py tests/test_principia_reach_xxvi.py \
  tests/test_oxoacid_ester_111.py tests/test_activated_acyl_transfer_110.py \
  tests/test_sulfonate_ester_transfer_111.py tests/test_etherification_acetal_false_vouch_xxvi.py \
  tests/test_poor_man_reaction_type_oracle.py tests/test_poor_man_span_local_recognizer.py \
  tests/test_v1_0_compatibility.py tests/test_v1_0_public_contract.py \
  tests/test_affordability_wire.py tests/test_service.py)
```

The main and donor orientation logs use the test formatting from `a3c1b2f`. The next independent discriminator is a marked-identity holdout with localized charge, alternative bond orders and spectator marks, replayed before V1 projection.

## Candidate source and installed wheel

[PR #186](https://github.com/femboy2112/SmartChem/pull/186) at `b15fc1c69b86effa4ccdf31ecce37e07f3515996` differs from the combined code above only in the changelog. A [fresh run of the same seven files](candidate.txt) on a clean detached checkout of this exact commit passed 80/80, zero skips. The [installed wheel run](wheel.txt) checked the isolated installation against its Python source entries and reproduced the six canonical responses from `ba8a0bb`. Only the two genuine released controls re-executed successfully. The wheel is a local trial build, still stamped 1.6.0. The checks are before any package version change.

From that detached checkout with the same absolute `PY`, `evidence` and `scratch` as above, using the same resolved wheel builder (setuptools 84.2.1), run the following commands.

```bash
"$PY" scripts/build_release.py --out "$scratch/trial"
uv venv --python "$PY" "$scratch/consumer"
uv pip install --python "$scratch/consumer/bin/python" "$scratch/trial/"*.whl
"$scratch/consumer/bin/python" -I "$evidence/replay_wheel.py" \
  "$scratch/trial" "$scratch/release.wire" "$scratch/combined.wire" > "$scratch/wheel.txt"
diff -u "$evidence/wheel.txt" "$scratch/wheel.txt"
```

## Reproducible packaging rehearsal

On `b15fc1c69b86effa4ccdf31ecce37e07f3515996`, both clean exports agreed on the wheel, canonical source archive, SHA manifest and per-file release manifest. The [install matrix](trial-install-matrix.json) reproduced the source behavior in fresh environments on 3.10, 3.11, 3.12 and 3.13 for both package formats. These [trial checksums](trial-SHA256SUMS) describe unreleased builds carrying the unchanged 1.6.0 version. They must never be confused with the published tag or reused for 1.6.1.

With `uv` and the four interpreters available, run this in a checkout of that head.

```bash
set -eu
t=$(mktemp -d)
python scripts/build_release.py --out "$t/one"
python scripts/build_release.py --out "$t/two"
diff -rq "$t/one" "$t/two"
(cd "$t/one" && sha256sum -c SHA256SUMS)
python experiments/v0_9_5_install_matrix.py --wheel "$t"/one/*.whl \
  --sdist "$t"/one/*.tar.gz --source-tree "$PWD" --source-python "$(command -v python)" \
  --out "$t/matrix" --work "$t/venvs"
```

[Live drift comparison](fingerprint.json) records identical output after the harness exclusions. Both [baseline](fingerprint-base.txt) and [corrected](fingerprint-oracle.txt) archival comparisons failed on exactly the same 115 keys. The baseline receipt remains unchanged.

## Intermediate water regression

[The water change](water.txt) passed 175/175 without skips on the source committed as `3afcc44b93fa1d68f04e37c68671ea5894c87fe4`, including R57 and R63. This run preceded the explicit-valence correction. From a checkout at that intermediate revision, run the following command.

```bash
PY="$PY" CHUNK_SIZE=4 scripts/run_suite.sh \
  tests/test_condensation_water.py tests/test_oxoacid_orientation.py \
  tests/test_lactonization_recognizer_xiv.py tests/test_imine_condensation_119.py \
  tests/test_poor_man_etherification_recognizer.py tests/test_poor_man_n_alkylation_recognizer.py \
  tests/test_etherification_acetal_false_vouch_xxvi.py tests/test_oxoacid_ester_111.py \
  tests/test_issue_126_forged_center.py tests/test_principia_reach_xxvi.py \
  tests/test_kinetics_identity_audit.py
```

## Second review · e53a3e4

[Fourteen additional public requests](coordination/summary.json) identified a five-coordinate nitrogen and an unsupported P–O–O ligand that still passed at `b15fc1c69b86effa4ccdf31ecce37e07f3515996`. These are visible in V1. Nitrogen at bond sum five must have the two terminal oxo groups of the admitted drawings. A phosphate centre must have the conventional oxo, alcohol or acid arms. The restrictions also demote some legitimate remote spectator configurations and alpha-substituted alcohols. See [scope controls](coordination/scope.txt) and the changelog at `e53a3e4c7c01f2d900f6646f562d17fd9e1e36c6`.

[Red](coordination/red.txt) reproduced nine failures. [Green](coordination/green.txt) ran 91 cases at the repaired head. The overlapping [batched check](coordination/focused.txt) passed 200 cases without skips. The 14 requests preserved search status and request and route identity across all three revisions. All 42 fresh responses passed canonical verified replay. Three released positives still replay. The eleven other released responses fail readiness verification on the final head. Some of these are deliberate demotions outside the predicate's scope. These finite checks cannot establish completeness or a chemical mechanism.

For reproduction, set OLD, NEW and FIXED to absolute paths of the three source trees listed in the summary, and PY to the development Python. Run the following from the ledger checkout. The two probe versions differ only in which revision verifies the older file.

```bash
set -eu
d=$PWD/docs/research/vitriol/v0/coordination
t=$(mktemp -d)
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
(cd "$t"
 PYTHONPATH="$OLD" "$PY" "$d/review.py" old > old.jsonl
 PYTHONPATH="$NEW" "$PY" "$d/review.py" new > new.jsonl
 PYTHONPATH="$FIXED" "$PY" "$d/fixed.py" fixed > fixed.jsonl
 for name in old new fixed
 do
   diff -u "$d/$name.jsonl" "$name.jsonl"
 done)
(cd "$FIXED"
 PY="$PY" scripts/run_suite.sh tests/test_oxoacid_*.py tests/test_condensation_water.py \
 tests/test_principia_reach_xxvi.py tests/test_etherification_acetal_false_vouch_xxvi.py \
 tests/test_closed_shell_scope.py tests/test_v1_0_compatibility.py tests/test_v1_0_public_contract.py \
 tests/test_affordability_wire.py tests/test_service.py)
```

The [archival drift lines](coordination/drift.txt) agree byte for byte with baseline. The live compact SHA-256 remains `3919bd48067d489468080e860750c17f24a2ff718c1bb522a6ec9ed5508cdcde` under the exclusions above. The [new trial builds](coordination/trial-SHA256SUMS) matched byte for byte in two independent clean exports. The first wheel replay command supplied a stale fixture set of a different size. The runner refused it before verification. After regenerating both six-case inputs with the same script, [isolated wheel replay](coordination/wheel.txt) again verified all six and rejected the four stale claims. Use the packaging commands above at the new pin.

The [second install matrix](coordination/install_matrix.json) matched all 13 commands on all eight clean environments across Python 3.10 through 3.13. These trial artifacts remain unreleased.
