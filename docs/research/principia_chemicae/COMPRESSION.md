# Certified reuse in bounded typed-event search

## Cached expansion and literal authority

The opt-in `EventExpansionCache` reuses the ordered raw producer result and its completeness bit. The scission key uses the built-in registry's semantic digest, positional target, ordered reagent tuple and cut limit. The lateral key uses the built-in family, enumerator and match limit. The coproduct key uses the closed producer and match limit. All three use the complete literal target value. The cache uses the existing `EnumerationCache` and its canonical work closure. An arbitrary provider with the same manifest can implement a different enumerator, so it receives direct evaluation. A regression injects a same-digest custom provider that returns a partial frontier and checks that it cannot consume a warmed built-in result.

**Local preservation theorem.** Assume the eligible producer returns a deterministic ordered value `(edges, exhaustive)` for the declared input and the process runs one fixed implementation. Replace any of its calls during search by a lookup of this literal value. After each action of the original depth-first generator, the two runs have the same active generator frames, ancestor sets, residual budgets, charged logical search counters and ordered candidate prefix. At a producer call their values agree by hypothesis. At a branch both runs independently apply the same stock, ancestor and depth checks to the same ordered edges. Both run the same step and route constructors. At a yield both run the same digest deduplication and stop on the same first new route beyond the result cap. Induction through this finite action sequence preserves the final receipt and full ordered candidates, including repeated candidates before deduplication, match-cap bits and provenance annotations carried by the output. This result applies to the search as observed through its existing value contracts.

Canonical work replay uses the verifier's distinct-once-per-context convention. An entry holds each touched accounted node and its own charge. On a hit the existing work meter charges absent nodes from that closure. The fixture comparison exercises this under a fresh `VerificationContext` for each search and compares exact work to the original. A just-below-threshold budget refuses the same lateral fixture in all modes. Conditions derivation, classification and route reconstruction occur outside the reused producer result.

**Refuted shortcut.** Even a fully specified producer key is too coarse for memoizing an entire route proof. With the same ring target and producer options, the on-hand open isomer yields one route. Changing only the stock yields none. The cached producer result can be shared because it proves which structural edges were enumerated. The route proof depends on terminal stock and prefix obligations. A second failure mode is same-identity positional graphs. The lateral producer receives positional atom values and supplies raw witnesses, so canonical digest equality is insufficient authority for this reuse. Tested reversed atom order still results in cache misses.

Process retention is capped at 32 entries, 512 transforms and 16,384 retained graph units. One entry can contain up to 128 transforms, 4,096 output graph units, 1,024 input material units and 1,024 canonical-work closure nodes. A larger entry is returned to the search and skipped by cache retention. These are admission counts. Peak RSS includes the interpreter, original search, verification context and any retained research cache. Total workload limits still come from the search and verification budgets. Clear the cache when replacing producer code in the same process.

## Ordinal certificate

For a vector of natural numbers `(a_0,...,a_(n-1))`, take the ordinal in Cantor normal form

$$
\rho(a)=\omega^{n-1}a_0+\cdots+\omega a_{n-2}+a_{n-1}.
$$

At the first changed coordinate, the coefficient determines order regardless of later growth. Each certified strict decrease terminates all infinite paths by well-foundedness of the ordinals. Finite branching and depth-first enumeration still need bounded producers and complete or explicitly truncated streams. For the current event search, the first decrease is in remaining coproduct events, atom count or remaining lateral hops, depending on event type. The independent depth gate consumes a depth allowance for each step. The rank checker applies the typed structural certificate to each actual route's reactants in retrosynthetic order. It retains duplicate reactants and refuses a route whose declared budget cannot support the recorded event.

For simultaneous obligations with finite multiplicity C(a), define

$$
\Phi(C)=\sum_{a\;\mathrm{decreasing}}\omega^{\rho(a)}C(a).
$$

At the greatest rank with changed multiplicity, decreasing the coefficient gives a strict descent. Replacing one obligation by finitely many lower-ranked obligations satisfies this condition regardless of how many children are created. The independent multiset checker compares count differences and rejects an added higher-rank obligation or an undischarged copy at the supposedly decreasing rank. A future hypergraph search must separately certify that its actual joint transition realizes the ranked replacement. The rank check gives termination of the declared search relation. Chemical feasibility and inventory legality require their own evidence.

## Composable material interfaces

For a fixed sequence of exact source marks, write `(r,d)` for its minimum initial inventory vector and signed final change. A single event with input bag `u` and output bag `v` has `r=u` and `d=v-u`. Composition gives

$$
(r_A,d_A) \triangleright (r_B,d_B)
= (\max(r_A,r_B-d_A),\ d_A+d_B).
$$

Indeed the two-domain constraints are `x≥r_A` and `x+d_A≥r_B`. Their intersection is precisely the upward-closed domain in the formula. Every legal start ends at `x+d_A+d_B`. This proves exact composition, minimality and associativity as equality of partial maps. Inventory coordinates carry identity, phase and compartment. Composition requires the same pinned source, boundary and event-kind policy. In particular, consuming and returning the same material has zero change and still requires its full input. Two ordered blocks can have the same final change and different minimum requirements.

The implementation folds exact marks using a prefix balance. Its independent replay control checks four sequences against all 64 vectors over a three-coordinate stock grid. It also checks associativity, the empty identity, boundary mutation, modeled and realized event-kind restrictions, and a hard mark limit. These interface summaries support hierarchy or cheap rejection of an insufficient stock assignment. The separately checked history capsule carries the marks and exact witnesses. Projected visit sequences, process feasibility and execution provenance each require their own evidence.

## Benchmark protocol

```bash
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python -m experiments.principia_event_cache
```

The [original fixture](compression_original.json) was captured from dossier commit `68d35dc0f7a13a70a46516d94a8260123aa41f17` before the code path changed. It includes literal result and recognition hashes, ordered candidate identifiers, independently recognized route identifiers, every receipt field, measured work and the source-file hash. The result encoding includes advisory fields that ordinary content digests omit. Each sampled mode must reproduce this frozen fixture. Recognition is replayed independently from producer caching and timed separately. Samples are separate subprocesses, with fixed Python hash seed and one BLAS/OpenMP thread. One untimed repetition warms a process. The disabled-warm and original-warm runs both keep SmartChem's pre-existing process caches. Cold runs still parse their input before timing. RSS is Linux process high-water RSS through search, including the untimed warm-up when present. The result applies to these fixtures and this worker.

The holdouts exercise a coproduct path, a lateral inverse cycle, a result cap, and an ethyl acetate pool with a genuine convergent solution in the separate DAG tests. The latter probes the typed **linear** search's boundary. Its higher cost motivated one repetition per mode there. The other cases use three repetitions per mode. All holdouts come from the existing repository corpus and exercise behavior beyond the initial scission and lateral controls.

## Measured results

All 110 samples passed the frozen result, work and recognition comparisons. Times below are milliseconds, using the median of three samples except the single-sample convergent boundary. Recognition time is recorded separately in the [benchmark receipt](compression_receipt.json). Resident memory is the maximum across samples of each listed warm mode, in MiB. The worker used Python 3.12.14, NumPy 2.3.5 and SciPy 1.17.0 on Linux x86-64 with an AMD EPYC 9V74 and cgroup limits of four CPU-equivalents and 16 GiB. Other campaign checks ran on the same worker, so timing and RSS differences are descriptive.

| Workload | Direct cold | Cached cold | Direct warm | Cached warm | Disabled warm | Warm RSS direct / cached | Canonical work | Candidates / recognized |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Scission | 1,897.87 | 1,702.16 | 298.66 | 121.88 | 313.37 | 25.25 / 25.25 | 10,975,033 | 2 / 2 |
| Lateral | 19.48 | 20.04 | 5.98 | 2.26 | 7.19 | 23.38 / 23.38 | 94,313 | 1 / 1 |
| Symmetry null | 5.08 | 6.04 | 2.60 | 0.49 | 2.78 | 23.25 / 23.25 | 1,662 | 0 / 0 |
| Match-starved | 7.41 | 7.35 | 2.14 | 0.56 | 2.00 | 23.25 / 23.25 | 32,468 | 0 / 0 |
| Coproduct holdout | 293.54 | 341.29 | 4.05 | 2.06 | 4.84 | 23.38 / 23.38 | 2,490,014 | 1 / 1 |
| Inverse cycle holdout | 14.45 | 14.95 | 12.04 | 2.40 | 11.26 | 23.38 / 23.38 | 11,884 | 0 / 0 |
| Convergent-boundary holdout | 14,934.87 | 12,702.23 | 6,960.25 | 3,906.70 | 8,103.78 | 26.88 / 27.25 | 64,881,402 | 19 / 1 |
| Result-cap holdout | 2,540.33 | 1,880.90 | 301.25 | 121.24 | 277.48 | 25.25 / 25.13 | 10,846,871 | 1 / 1 |

Repeated scission took 0.122 s cached versus 0.299 s direct and 0.313 s disabled at the same 10,975,033 canonical work units. The cold coproduct and symmetry cases took longer with the cache. The convergent-boundary case reached 39 logical nodes. Its eight built-in producer calls per node account for 312 raw calls in the original routine. The cached routine recorded 96 compute misses and zero retained-entry hits in its warm replay, with the per-verification-context memo handling the repeated literal keys. Its single timing and higher RSS do not establish a repeatable speedup on convergent or larger workloads. Its one recognized candidate is a structural recognition result.

The next compression threshold is full-context obligations with an independent proof checker and a bounded DAG benchmark. Required keys include the remaining stock and quantities, unfulfilled demands, relevant ancestors, provider authority, conditions and ordering contract. Before sharing a recursive generator result, a future implementation must encode the exact stop prefix and its counter effects; a complete cached suffix cannot be charged or emitted as though a capped caller had traversed all of it. The current cache reuses producer enumerations, while the separate history capsule interns exact witness suffixes. Both leave exhaustive output enumeration subject to its output-size lower bound.
