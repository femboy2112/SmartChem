# C · formal addition · preregistered acceptance 1

Base `f7b264a5ae30d5595d3f9f2f91961368dcb2a54e` (#187). This scope was frozen
before running the new provider, structural controls or timing workloads.
Any changed criterion needs a fresh dated entry with the failed result retained.

## Closed grammar

* Two accounting locations A and B. Each can hold fumarate dianion with
  declared trans geometry, water, oxygen-18 water, malate dianion of declared
  S or R configuration with unspecified hydroxyl isotope or labelled hydroxyl
  oxygen-18. All other isotopes are unspecified. Explicit localized carboxylate
  charges. Unknown phase. Positive integer molecule copies only, at most 2048
  explicit atoms per inventory. Empty stock is valid.
* In either location, S and R each consume one fumarate and one water and
  yield one like-named product. S18 and R18 use oxygen-18 water. Move marks
  transfer one water copy between locations with no identity change, from the
  location named by the mark. Each mark is prefixed by A/ or B/ and spelled
  S, R, S18, R18, move or move18. Exactly one declared map witness per mark.
  Equivalent hydrogens and symmetric substrate ends make lineage ambiguous.
  Distinct orderings count separately, including moves returning to their origin.
* Decompilation requires an ordered word and the full final stock. Check an
  exact partial inverse at every prefix, with the same atom maps, marked nodes
  and joint demand from either direction. No general inverse inference.
* Search exact endpoint equality breadth first, lexicographic mark order,
  keeping the empty word when applicable. Depth 0–6, work 0–4096, one unit
  per attempted mark including misses. Incomplete precisely when a pending
  attempt is denied. No pruning of equivalent routes or loop removal.
* Formal accounting only. No phase, mechanism, selectivity, rate, operating
  conditions, transport law, threshold for physical feasibility, or measured
  observation. No model admission. No arbitrary chemistry, plugins or code in
  requests. Source-tree research API. Frozen 1.x contracts stay unchanged.

## Discriminators and withheld cases

All checks require exact equality or rejection as specified. No tolerance.

1. Check every explicit H atom type, isotope, local charge, bond and both map
   directions against a literal structure oracle. Declare an E bond consumed
   and S/R centre created. Reject cis substitution, missing and contradictory
   configuration, mirror swap, isotope relocation, charge relocation,
   constitutional isomer, H permutation of the designated witness, extra or
   missing edit, wrong location and rehashed evidence. Check all graph nodes
   independently using RDKit explicit H, CIP, E/Z and a renumbering.
   Withhold S18 versus R18 and deuterated water from tuning. Distinguish
   legacy projection losses from marked identity.
2. Check demand, composition at every split, forward and backward chronology,
   atom and signed charge balance on both locations jointly. Refuse use of a
   single water twice or use before delivery. Include parallel placements,
   missing marks, repeated motifs, zero demand and a nonempty loop.
3. Compare the full ordered route list, statuses and logical work to a
   standalone word enumerator with signed counters. Seed 20261218, 48 small
   cases, depths 0–4, including cap 0, 1, 11, 12 and exhaustion. Check
   every work prefix on a tiny instance. Recheck truncated and forged results
   by source-bound replay. Reject duplicate keys, floats, nonfinite numbers,
   booleans in integer positions, over-budget input and extra fields on ingress.
4. If timing transition reuse, fix direct reference versus per-run cached
   transitions on empty, tiny, repeated A/B water and mixed presence of both
   isotopes and substrates. Include depth 5, work 4096, a cold first run and
   nine warm repeats. Report median, p95, process RSS, setup and lookup costs
   including misses and slowdowns. Parity on every byte before timing.
   No automatic selection or blanket speed claim.
