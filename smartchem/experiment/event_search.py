"""Bounded typed-event route search (#104 / #123 / #125) -- the 1.4 opt-in lateral/event frontier.

WHY THIS MODULE EXISTS (the obstruction, read across the three issues).
``search_routes`` (:mod:`smartchem.experiment.routes`) is a bounded retrosynthesis whose ONLY event is a
capped scission, and its termination rests on invariant **W1**: every precursor has *strictly fewer atoms*
than the target (``structure_descent.py`` enforces ``len(product.atoms) < len(reactant.atoms)``).  Two
independent walls follow (the coverage audit's W0.1 and #125):

* **#104 -- the rank wall.**  A rank-FLAT isomerization (a [3,3] sigmatropic shift, an electrocyclization)
  preserves atom count, so W1 is unsatisfiable for it; forcing one through the decompiler calls ``forget()``,
  which a :class:`~smartchem.lateral_rewrite.LateralRewriteEdge` refuses *by design*.  The sigmatropic /
  electrocyclic families are therefore oracle-VOUCHED (:mod:`smartchem.lateral_rewrite`) yet UNREACHABLE from
  the route search (#123 sub-gap a).
* **#125 -- the arity wall.**  Even with the rank relaxed, a ``CappedScission`` structurally requires >=2
  disconnected product components and a consumed mediator, so it can represent neither a connected 1->1
  rearrangement nor an intramolecular conversion that keeps its skeleton together and expels a coproduct.

THE TYPED-EVENT TAXONOMY (#125 acceptance clause 1 -- distinct typed classes, scission NOT overloaded).
This module keeps the strict scission contract untouched and classifies every search event into exactly one
of (:class:`EventType`):

* ``SCISSION`` -- assembled from >=2 strictly-smaller fragments (the inherited W1 grammar; rank-descending).
* ``CONNECTED_LATERAL`` -- a single connected precursor of the SAME atom count (a [3,3] sigmatropic or an
  electrocyclic ring open/close); rank-flat, reagentless, no coproduct.
* ``INTRAMOLECULAR_COPRODUCT`` -- a single connected principal precursor LARGER than the target, expelling a
  conserved coproduct (lactonization, Dieckmann, intramolecular aldol condensation).  WIRED LIVE in OPERATION XIV:
  :func:`smartchem.intramolecular_condensation.retro_lactonization_enumeration` is the bounded event provider for
  the lactonization subfamily, which proves intramolecularity AT THE GENERATOR (it opens only in-ring ester
  linkages, so the precursor stays one connected molecule and the forward esterification closes a bond within it)
  and REPORTS its exhaustiveness (a truncated candidate-site scan cannot feed a COMPLETE receipt).  The oracle now
  carries a generator-independent lactonization recognizer (the 25th class), so a type-3 step the search emits is
  VOUCHED, not demoted.  This event is RANK-INCREASING (the hydroxy-acid precursor is larger than the lactone
  target), which the pure ``(atom_count, hops_left)`` measure could not admit; the termination proof below is
  extended to the three-component ``(coproduct_events_left, atom_count, hops_left)`` measure (``max_coproduct_events``
  bounds the type-3 events per route exactly as ``lateral_hops`` bounds the laterals).  ``CappedScission``'s
  >=2-component contract (#125) still cannot represent it -- this is a SEPARATE typed producer, not an overloaded
  scission.  :func:`classify_event` still certifies only its SHAPE; the intramolecular connectivity is the
  PRODUCER's and the RECOGNIZER's proof obligation (both carry the atom-map), never the shape check's.

THE TERMINATION PROOF (#125 acceptance clause 4; the #104 "well-founded non-atom-count measure").  Termination
is OVERDETERMINED -- two independent well-founded measures each strictly decrease on every recursion edge.  Be
precise about which one the code OPERATIVELY enforces (d'Alembert's correction -- the prose matches the code):

* THE OPERATIVE BOUND (what the recursion actually enforces): ``max_depth - depth``.  EVERY recursion edge --
  SCISSION and CONNECTED_LATERAL alike -- recurses through ``_branch`` at ``depth + 1`` (a lateral hop costs a
  depth increment, not only a hop), and ``routes_making`` returns at ``depth > max_depth``.  So ``max_depth -
  depth`` strictly decreases on every edge and bounds the recursion depth; with finite branching at each node
  (``cut_budget`` bounds the scission candidates, ``lateral_match_budget`` x the family set bounds the lateral
  candidates) the whole search tree is finite.  This is the guard that halts the search in practice.

* THE INDEPENDENT CHEMICAL CERTIFICATE: the LEXICOGRAPHIC TRIPLE
  ``M(t, cop_left, hops_left) = (cop_left, len(t.atoms), hops_left)`` on ``N x N x N`` (OPERATION XIV extended the
  pair to a triple to admit the rank-INCREASING coproduct event).  On every recursion edge ``M`` strictly
  decreases in the lexicographic order, so the search would terminate even with ``max_depth`` UNBOUNDED:

    - SCISSION recurses onto a precursor with ``len < len(t.atoms)`` (W1) at the SAME ``cop_left`` and
      ``hops_left``: the 1st component is unchanged, the 2nd strictly DROPS.
    - CONNECTED_LATERAL recurses onto an isomer of the SAME atom count with ``hops_left - 1`` at the same
      ``cop_left``: the 1st and 2nd components are unchanged, the 3rd strictly DROPS.
    - INTRAMOLECULAR_COPRODUCT recurses onto a precursor LARGER than the target (``len > len(t.atoms)``, the
      hydroxy acid carries the expelled water's atoms) with ``cop_left - 1``: the 1st, MOST-significant component
      strictly DROPS, so ``M`` decreases regardless of the 2nd component INCREASING.  This is exactly why the
      coproduct budget must be the most significant component -- it is the only thing that dominates the atom-count
      growth a rank-increasing step causes.

  ``N x N x N`` under the lexicographic order is well-founded (no infinite strictly-descending chain), so the search
  halts.  A single monotone atom-count measure could admit NEITHER a rank-flat hop NOR a rank-increasing coproduct;
  this triple does both, WITHOUT weakening W1 for scission.  ``M`` is what makes ``lateral_hops`` and
  ``max_coproduct_events`` meaningful per-route COMPLETENESS parameters (genuine bounds on lateral / type-3 events)
  rather than termination crutches.

CONSEQUENCE (stated so the prose does not hide it).  Because a lateral hop AND a coproduct event each also consume
a depth increment (every edge recurses through ``_branch`` at ``depth + 1``), a route whose COMBINED recursion depth
exceeds ``max_depth`` is unreachable even though ``M`` alone would admit it.  This is not silent: such a cut
increments ``depth_truncated`` and the receipt reports ``complete == False`` (fail-closed).  The ISSUE-124 ancestor
guard (inherited from ``search_routes``) additionally refuses a precursor equal to one of the branch's own non-stock
ancestors, so a rank-flat inverse cycle ``A -> B -> A`` is cut outright.  A cycle THROUGH a coproduct event is
impossible under ``M`` for a stronger reason: ``cop_left`` only ever decreases and never resets, so no state can
recur across a coproduct step (belt and suspenders -- the ancestor guard, plus the strictly monotone triple).

THE OPT-IN / REPLAY-INTEGRITY BOUNDARY (#125 acceptance clause 4; the V1_5 program's 1.4 scope).
``search_routes`` and its frozen :class:`RouteSearchReceipt` schema are **not touched** -- this is a separate
opt-in entry point with its own :class:`EventRouteSearchReceipt` (not part of the 1.0 replay surface).  A
CONNECTED_LATERAL step is assembled with ``ExperimentStep.from_transform(edge, envelope=None)``, the
``forget()``-FREE path (#123): a lateral edge NEVER enters the decompiler / conditions path.  Setting
``lateral_hops=0`` reproduces exactly the pure-scission grammar of ``search_routes`` (a tested equivalence).

STRUCTURAL TYPE-VALIDITY ONLY (Problem A).  A found route is a chain of conservation-valid, oracle-vouchable
events; reachability here is NEVER feasibility, rate, selectivity, or thermal allowedness.  Everything fails
CLOSED: a truncated search reports INCOMPLETE and never claims it found every route.
"""
from __future__ import annotations

from dataclasses import dataclass
from enum import Enum

from ..category import Molecule
from ..contracts import Digestible, canonical_digest
from ..intramolecular_condensation import retro_lactonization_enumeration
from ..lateral_rewrite import LATERAL_FAMILIES, _SigmatropicFamily, guarded_isomer_edges
from ..transform_provider import (
    DEFAULT_TRANSFORM_REGISTRY,
    ProviderUse,
    TransformProviderRegistry,
    assert_registry_supports_use,
    search_algebra_digest,
)
from .event_cache import EventExpansionCache
from .routes import _conditions_for, _ident, _refuse_charged_target
from .step import ExperimentRoute, ExperimentStep

#: Receipt schema id (opt-in; deliberately NOT the frozen RouteSearchReceipt schema -- replay integrity).  BUMPED to
#: v2 in OPERATION XIV: the grammar gained a third event producer (INTRAMOLECULAR_COPRODUCT / lactonization) and the
#: receipt gained its coproduct budget + truncation counters -- an explicit, versioned coverage transition, never a
#: silent schema mutation.  (This is the opt-in event-route surface, NOT the frozen 1.0 RouteSearchReceipt.)
EVENT_ROUTE_SEARCH_RECEIPT_SCHEMA = "smartchem.experiment.event-route-search-receipt/v2"
EVENT_ROUTE_SEARCH_RESULT_SCHEMA = "smartchem.experiment.event-route-search-result/v2"


@dataclass(frozen=True)
class CoproductProducer:
    """A bounded INTRAMOLECULAR_COPRODUCT (type-3) producer: ``enumerate(target, budget=...)`` returns a record with
    ``.edges`` (decomposition-convention edges whose synthesis expels a coproduct) and ``.exhaustive`` (whether the
    candidate-site scan was complete).  Not a TransformProvider: a type-3 step is rank-INCREASING, so it never enters
    the W1 registry / decompiler path; it is consumed only by :func:`search_event_routes`."""

    provider_id: str
    enumerate: object

    def __post_init__(self) -> None:
        if not (isinstance(self.provider_id, str) and self.provider_id):
            raise ValueError("provider_id must be a non-empty string")
        if not callable(self.enumerate):
            raise ValueError("enumerate must be callable")


#: The lactonization producer (OPERATION XIV) -- the DEFAULT type-3 grammar.
LACTONIZATION_PRODUCER = CoproductProducer("lactonization-v1", retro_lactonization_enumeration)
#: The default producer set.  With it, the receipt, the grammar digest and every route are byte-identical to the
#: single-producer grammar that shipped in 1.6.0.
DEFAULT_COPRODUCT_PRODUCERS: tuple[CoproductProducer, ...] = (LACTONIZATION_PRODUCER,)
#: The CLOSED set of producers ``search_event_routes`` accepts, matched by object IDENTITY.  A caller cannot register
#: a new type-3 producer (one would need its own oracle class and review), and a look-alike reusing a built-in
#: ``provider_id`` is refused, so the grammar digest -- which names producers by id -- always names the code that ran.
#: Lactonization is the ONLY resident: the #116 dehydration producer that this registry carried on its origin branch
#: was left on the table -- diseased chemistry, not salvaged.  The mechanism is sound empty-handed of it.
KNOWN_COPRODUCT_PRODUCERS: tuple[CoproductProducer, ...] = (LACTONIZATION_PRODUCER,)


class UnknownCoproductProducerError(TypeError):
    """``coproduct_producers`` named something other than a built-in producer object (closed set, matched by ``is``)."""


class EventClassificationError(ValueError):
    """A step's reactant/product shape matches none of the three typed event classes (fail-closed)."""


class EventType(Enum):
    """The three typed event classes (#125).  Each search step is exactly one; the scission contract is kept
    strict rather than overloaded with the laterals' arity."""

    #: assembled from >=2 strictly-smaller fragments -- the inherited W1 rank-descending grammar.
    SCISSION = "SCISSION"
    #: one connected precursor, SAME atom count, no coproduct -- a [3,3] sigmatropic / electrocyclic rank-flat hop.
    CONNECTED_LATERAL = "CONNECTED_LATERAL"
    #: one connected principal precursor LARGER than the target, expelling a conserved coproduct.  WIRED LIVE
    #: (OPERATION XIV): the lactonization provider emits it and the 25th oracle class vouches it.
    #: CERTIFICATE BOUNDARY (recognition vs. the name): classify_event certifies only this SHAPE -- one
    #: connected principal precursor, rank-larger than the target, expelling >=1 coproduct.  It does NOT certify
    #: the "intramolecular" (connectivity-preserving) chemistry the name evokes: distinguishing a genuine
    #: intramolecular rearrangement-with-coproduct (lactonization, Dieckmann) from an INTERmolecular 1->many
    #: FRAGMENTATION (e.g. a retro-Diels-Alder, cyclohexene -> butadiene + ethylene) requires an atom-map between
    #: precursor and products that a constitution-only Molecule does not carry -- both have the identical shape.
    #: The intramolecular property is therefore the PRODUCER's proof obligation (the generator that wires this
    #: class live -- future work -- builds the step from a known intramolecular transform and so carries the
    #: atom-map), NOT this shape recognizer's.  A nonlocal property is proven by the model that has it, never
    #: proxied by a local shape check that cannot.
    INTRAMOLECULAR_COPRODUCT = "INTRAMOLECULAR_COPRODUCT"


def classify_event(step: ExperimentStep) -> EventType:
    """Classify a SYNTHESIS :class:`ExperimentStep` into its :class:`EventType`, CERTIFYING the structural
    invariants each class asserts -- not merely matching a coarse shape.

    The returned type is a certificate: SCISSION is returned only for an arity->=2 assembly whose every fragment
    is strictly smaller than the target (the W1 rank-descent); the single-precursor classes are reached only when
    there is exactly one (connected-by-construction) reactant molecule.  This is a pure RECOGNITION projection,
    independent of the REACHABILITY projection (the search grammar): it holds a hand-built step to the same
    invariants the grammar enforces at generation, so a step that CONSERVES but is no rank-descending assembly
    (e.g. an ester hydrolysis whose principal reactant exceeds the target) is NOT laundered into SCISSION by its
    2-reactant arity.

    Fail-closed: a step certifying none of the three classes raises :class:`EventClassificationError` -- an
    unrecognized event is refused, never silently bucketed.  Used for the per-event-type receipt counts and as
    the structural witness that the taxonomy is complete (a hand-built intramolecular-coproduct step classifies
    as the DEFERRED class, exhibiting that the category exists but has no producer in the shipped search)."""
    if type(step) is not ExperimentStep:
        raise EventClassificationError("classify_event expects an ExperimentStep")
    target_atoms = len(step.target.atoms)
    # ARITY by MULTIPLICITY, not distinct identity: a scission into two IDENTICAL fragments (AcOH + AcOH -> Ac2O +
    # H2O) has one distinct id but is plainly an arity->=2 assembly.  A lateral / intramolecular event is a single
    # input molecule (an isomerization or an intramolecular rearrangement is 1->1 or 1->1+coproduct, reagentless),
    # so exactly-one reactant MOLECULE is the clean separator; a scission always has >=2 (capped-scission's
    # >=2-component contract, read backward, yields >=2 precursor molecules even when they coincide).
    if len(step.reactants) >= 2:
        # ARITY alone is NOT the SCISSION certificate.  The class CLAIMS ">=2 strictly-smaller fragments" (the
        # inherited W1 rank-descent), so the recognizer must CERTIFY that rank property, not infer it from the
        # fact that the bounded search would only ever have produced a W1 scission.  A conserving 2->2 transfer /
        # hydrolysis whose principal reactant is NOT smaller than the target -- ester hydrolysis, methyl acetate
        # (11 atoms) + water -> acetic acid target (8) + methanol -- is a real, buildable step that is no
        # rank-descending assembly and matches no typed event class; it is REFUSED fail-closed, never mislabeled
        # SCISSION.  This is the recognition-vs-reachability separation made load-bearing: classify_event holds a
        # hand-built step to the SAME invariant the grammar enforces at generation (structure_descent W1, "every
        # fragment strictly fewer atoms than the parent"), so the returned EventType is a CERTIFICATE of W1 rather
        # than a shape guess that trusts the step's provenance.
        if all(len(r.atoms) < target_atoms for r in step.reactants):
            return EventType.SCISSION                  # assembled from >=2 strictly-smaller fragments (W1 descent)
        raise EventClassificationError(
            f"a >=2-reactant step is a SCISSION only when every fragment is strictly smaller than the target "
            f"(the W1 rank-descent the class certifies); got reactant atom counts "
            f"{sorted(len(r.atoms) for r in step.reactants)} against target atoms={target_atoms}"
        )
    # Exactly one precursor MOLECULE from here -- and since a Molecule of >1 atom is one connected species by
    # construction (category.Molecule refuses a disconnected graph), "one connected precursor" is GUARANTEED by
    # arity==1; the laterals' connectedness claim needs no separate check (it cannot be violated).
    precursor = step.reactants[0]
    precursor_atoms = len(precursor.atoms)
    target_id = _ident(step.target)
    coproducts = [p for p in step.products if _ident(p) != target_id]
    if not coproducts and precursor_atoms == target_atoms:
        return EventType.CONNECTED_LATERAL             # 1->1 rank-flat isomerization / ring open-close
    if coproducts and precursor_atoms > target_atoms:
        # SHAPE only (DEFERRED class): 1 larger connected principal -> target + coproduct.  This does NOT certify
        # the "intramolecular" chemistry -- an intermolecular retro-fragmentation has the identical shape and no
        # atom-map exists here to tell them apart; the producer carries that proof.  See the EventType docstring.
        return EventType.INTRAMOLECULAR_COPRODUCT
    raise EventClassificationError(
        f"step shape (precursor atoms={precursor_atoms}, target atoms={target_atoms}, "
        f"coproducts={len(coproducts)}) matches no typed event class"
    )


# --------------------------------------------------------------------------------------------------------------------
# Honest completeness receipt (opt-in schema; fail-closed).
# --------------------------------------------------------------------------------------------------------------------

@dataclass(frozen=True)
class EventRouteSearchReceipt(Digestible):
    """What was searched and whether the bounded typed-event grammar was exhausted -- an HONEST completeness
    fact, never a claim about chemistry.  ``complete`` is ``True`` only when NOTHING was truncated: no scission
    cut-budget hit, no lateral match-budget hit, no depth truncation, no lateral-hop truncation, and the result
    limit was not saturated.  A declared ``lateral_hops`` bound that some node WANTED to exceed is a truncation
    (like ``max_depth``) -- a search that explored <=H hops cannot claim it found every lateral route."""

    schema_version: str
    max_depth: int
    max_routes: int
    cut_budget: int
    lateral_hops: int
    lateral_match_budget: int
    max_coproduct_events: int            # per-route budget of INTRAMOLECULAR_COPRODUCT (type-3) events (OPERATION XIV)
    coproduct_match_budget: int          # the candidate-site scan budget per coproduct expansion
    expansions_attempted: int
    incomplete_expansions: int           # scission cut-budget hit at some node
    lateral_match_truncated: int         # a lateral family's kernel match enumeration hit lateral_match_budget
    coproduct_match_truncated: int       # a coproduct candidate-site scan was non-exhaustive (hit coproduct_match_budget)
    depth_truncated: int                 # a linear-expandable branch cut solely by max_depth
    lateral_hops_truncated: int          # a node had lateral edges but hops_left == 0 (declared-bound truncation)
    coproduct_events_truncated: int      # a node had coproduct edges but cop_left == 0 (declared-bound truncation)
    result_limit_saturated: bool
    results_returned: int
    nodes_visited: int
    scission_events_considered: int
    lateral_events_considered: int
    coproduct_events_considered: int
    candidates_emitted: int
    target_identity_digest: str
    terminal_policy_digest: str
    transform_grammar_digest: str

    def __post_init__(self) -> None:
        if self.schema_version != EVENT_ROUTE_SEARCH_RECEIPT_SCHEMA:
            raise ValueError(f"schema_version must be exactly {EVENT_ROUTE_SEARCH_RECEIPT_SCHEMA!r}")
        for name in ("max_depth", "max_routes", "cut_budget", "lateral_match_budget", "coproduct_match_budget"):
            if type(getattr(self, name)) is not int or getattr(self, name) <= 0:
                raise ValueError(f"{name} must be a positive integer")
        for name in ("lateral_hops", "max_coproduct_events"):
            if type(getattr(self, name)) is not int or getattr(self, name) < 0:
                raise ValueError(f"{name} must be a non-negative integer")

    @property
    def complete(self) -> bool:
        """``True`` iff the bounded typed-event grammar was exhausted with NO truncation of any kind."""
        return (
            self.incomplete_expansions == 0
            and self.lateral_match_truncated == 0
            and self.coproduct_match_truncated == 0
            and self.depth_truncated == 0
            and self.lateral_hops_truncated == 0
            and self.coproduct_events_truncated == 0
            and not self.result_limit_saturated
        )

    def summary(self) -> str:
        done = "COMPLETE within grammar" if self.complete else "INCOMPLETE (truncated)"
        return (
            f"event-route search: {self.results_returned} route(s), {done}; depth<={self.max_depth}, "
            f"lateral_hops<={self.lateral_hops}, coproduct_events<={self.max_coproduct_events}; nodes visited="
            f"{self.nodes_visited}; scission events={self.scission_events_considered}, lateral events="
            f"{self.lateral_events_considered}, coproduct events={self.coproduct_events_considered}; "
            f"truncations: scission-budget={self.incomplete_expansions}, lateral-match="
            f"{self.lateral_match_truncated}, coproduct-match={self.coproduct_match_truncated}, depth="
            f"{self.depth_truncated}, hops={self.lateral_hops_truncated}, coproduct-events="
            f"{self.coproduct_events_truncated}, result-limit={self.result_limit_saturated}."
        )


@dataclass(frozen=True)
class EventRouteSearchResult(Digestible):
    """The candidate typed-event routes plus the completeness receipt.  A route is a chain of oracle-vouchable
    events (scission + lateral); evidence rungs judge feasibility -- this only enumerates conservation-valid,
    structurally-valid assemblies within the declared bounded grammar."""

    schema_version: str
    routes: tuple[ExperimentRoute, ...]
    receipt: EventRouteSearchReceipt
    searched_target_on_hand: bool

    def __post_init__(self) -> None:
        if self.schema_version != EVENT_ROUTE_SEARCH_RESULT_SCHEMA:
            raise ValueError(f"schema_version must be exactly {EVENT_ROUTE_SEARCH_RESULT_SCHEMA!r}")

    def event_type_counts(self) -> dict[EventType, int]:
        """Per-:class:`EventType` count over every step of every returned route (reporting only; fail-closed via
        :func:`classify_event`)."""
        counts: dict[EventType, int] = {t: 0 for t in EventType}
        for route in self.routes:
            for step in route.steps:
                counts[classify_event(step)] += 1
        return counts


def search_event_routes(
    target: Molecule,
    *,
    reagents: tuple[Molecule, ...],
    available: tuple[Molecule, ...] = (),
    commodities: tuple[Molecule, ...] = (),
    max_depth: int = 2,
    max_routes: int = 100,
    cut_budget: int = 20_000,
    lateral_families: tuple[_SigmatropicFamily, ...] = LATERAL_FAMILIES,
    lateral_hops: int = 1,
    lateral_match_budget: int = 100_000,
    max_coproduct_events: int = 1,
    coproduct_match_budget: int = 10_000,
    registry: TransformProviderRegistry = DEFAULT_TRANSFORM_REGISTRY,
    coproduct_producers: tuple[CoproductProducer, ...] = DEFAULT_COPRODUCT_PRODUCERS,
    expansion_cache: EventExpansionCache | None = None,
) -> EventRouteSearchResult:
    """Bounded typed-event retrosynthesis: find routes to ``target`` that interleave rank-descending SCISSION
    events with up to ``lateral_hops`` rank-flat CONNECTED_LATERAL hops and up to ``max_coproduct_events``
    rank-INCREASING INTRAMOLECULAR_COPRODUCT events (lactonization), terminating on the lexicographic
    ``(coproduct_events_left, atom_count, hops_left)`` measure (see the module docstring's proof).  Opt-in;
    ``search_routes`` and its frozen receipt are untouched.

    ``reagents`` / ``available`` / ``commodities`` terminate a branch exactly as in ``search_routes`` (keyed by
    canonical identity, never by formula).  ``lateral_hops`` is the per-ROUTE budget of lateral events (default
    1; ``0`` reproduces the pure-scission grammar when ``max_coproduct_events`` is also ``0``).
    ``max_coproduct_events`` is the per-ROUTE budget of type-3 lactonization events (default 1; ``0`` disables the
    coproduct producer).  ``lateral_families`` defaults to every vouched lateral family (the [3,3] sigmatropics +
    electrocyclizations -- the forcing consumers #123 names).  The receipt is an honest completeness fact:
    INCOMPLETE whenever any budget, the depth, the lateral-hop bound, the coproduct-event bound, or the result
    limit truncated the search.

    ``coproduct_producers`` names the type-3 producers (default ``(LACTONIZATION_PRODUCER,)``, the 1.6.0 grammar).
    The set is CLOSED: only the built-in objects in :data:`KNOWN_COPRODUCT_PRODUCERS` are accepted (by identity);
    anything else raises :class:`UnknownCoproductProducerError`.  The set is canonicalised (sorted by id) before the
    search, so caller order cannot change routes, truncation or digests.  Every producer shares the ONE per-route
    ``max_coproduct_events`` budget and ``coproduct_match_budget``, so the termination measure is unchanged.  A
    non-default producer set is folded into the grammar digest; the default set leaves it byte-identical.

    An explicit research ``expansion_cache`` reuses raw immutable built-in producer results by literal inputs.
    Every branch, route witness and logical receipt counter is still reconstructed by the search.
    """
    if type(target) is not Molecule:
        raise TypeError("target must be a Molecule")
    if expansion_cache is not None and type(expansion_cache) is not EventExpansionCache:
        raise TypeError("expansion_cache must be an EventExpansionCache or None")
    if type(coproduct_producers) is not tuple:
        raise TypeError("coproduct_producers must be a tuple of built-in CoproductProducer objects")
    for producer in coproduct_producers:
        if not any(producer is known for known in KNOWN_COPRODUCT_PRODUCERS):
            raise UnknownCoproductProducerError(
                f"coproduct_producers accepts only the built-in producers "
                f"{tuple(k.provider_id for k in KNOWN_COPRODUCT_PRODUCERS)} (matched by identity); got {producer!r}")
    if len({p.provider_id for p in coproduct_producers}) != len(coproduct_producers):
        raise ValueError("coproduct_producers must not repeat a provider_id")
    # canonical order: the caller's ordering must not change which routes survive max_routes or the result digest.
    coproduct_producers = tuple(sorted(coproduct_producers, key=lambda p: p.provider_id))
    assert_registry_supports_use(registry, ProviderUse.LINEAR_ROUTE)
    for name, value in (("max_depth", max_depth), ("max_routes", max_routes), ("cut_budget", cut_budget),
                        ("lateral_match_budget", lateral_match_budget),
                        ("coproduct_match_budget", coproduct_match_budget)):
        if type(value) is not int or value <= 0:
            raise ValueError(f"{name} must be a positive integer")
    for name, value in (("lateral_hops", lateral_hops), ("max_coproduct_events", max_coproduct_events)):
        if type(value) is not int or value < 0:
            raise ValueError(f"{name} must be a non-negative integer")

    on_hand = {_ident(m) for m in (*available, *reagents, *commodities)}
    if len(coproduct_producers) == 1 and coproduct_producers[0] is LACTONIZATION_PRODUCER:
        coproduct_grammar = ("coproduct", "lactonization-v1", max_coproduct_events)   # the 1.6.0 digest, byte-stable
    else:
        coproduct_grammar = ("coproduct", tuple(sorted(p.provider_id for p in coproduct_producers)),
                             max_coproduct_events)
    grammar_digest = canonical_digest((
        "event-route",
        search_algebra_digest("linear-route", registry),
        tuple(sorted(f.provider_id for f in lateral_families)),
        lateral_hops,
        coproduct_grammar,
    ))
    identity = dict(
        target_identity_digest=_ident(target),
        terminal_policy_digest=canonical_digest(("terminal-policy", "STRUCTURE", frozenset(on_hand))),
        transform_grammar_digest=grammar_digest,
    )

    def _receipt(*, expansions, incomplete, lat_trunc, cop_match_trunc, depth_trunc, hops_trunc, cop_events_trunc,
                 result_sat, results, nodes, scission_ev, lateral_ev, cop_ev, emitted) -> EventRouteSearchReceipt:
        return EventRouteSearchReceipt(
            EVENT_ROUTE_SEARCH_RECEIPT_SCHEMA, max_depth, max_routes, cut_budget, lateral_hops,
            lateral_match_budget, max_coproduct_events, coproduct_match_budget,
            expansions, incomplete, lat_trunc, cop_match_trunc, depth_trunc, hops_trunc, cop_events_trunc,
            result_sat, results, nodes, scission_ev, lateral_ev, cop_ev, emitted, **identity,
        )

    if _ident(target) in on_hand:
        # the search ran and terminated immediately: the zero counters are a measurement, not UNKNOWN.
        return EventRouteSearchResult(
            EVENT_ROUTE_SEARCH_RESULT_SCHEMA, (),
            _receipt(expansions=0, incomplete=0, lat_trunc=0, cop_match_trunc=0, depth_trunc=0, hops_trunc=0,
                     cop_events_trunc=0, result_sat=False, results=0, nodes=0, scission_ev=0, lateral_ev=0,
                     cop_ev=0, emitted=0),
            True,
        )

    seen_routes: dict[str, ExperimentRoute] = {}
    expansions_attempted = 0
    incomplete_expansions = 0
    lateral_match_truncated = 0
    coproduct_match_truncated = 0
    depth_truncated = 0
    lateral_hops_truncated = 0
    coproduct_events_truncated = 0
    result_limit_saturated = False
    nodes_visited = 0
    scission_events_considered = 0
    lateral_events_considered = 0
    coproduct_events_considered = 0
    candidates_emitted = 0

    # Only the audited default registry and literal material tuples are admitted here. Custom providers
    # need independent purity and authority contracts before their results can be shared across requests.
    scission_cacheable = (expansion_cache is not None and registry is DEFAULT_TRANSFORM_REGISTRY
                          and type(reagents) is tuple and all(type(m) is Molecule for m in reagents))
    scission_context = registry.digest if scission_cacheable else None

    def enumerate_scissions(t: Molecule):
        if scission_cacheable:
            return expansion_cache._reuse(
                ("scission", scission_context, t, reagents, cut_budget), (t, *reagents),
                lambda: registry.enumerate(t, reagents, budget=cut_budget),
            )
        return registry.enumerate(t, reagents, budget=cut_budget)

    def enumerate_lateral(family: _SigmatropicFamily, t: Molecule):
        if expansion_cache is not None and any(family is known for known in LATERAL_FAMILIES):
            return expansion_cache._reuse(
                ("lateral", guarded_isomer_edges, family, t, lateral_match_budget), (t,),
                lambda: guarded_isomer_edges(family, t, budget=lateral_match_budget),
            )
        return guarded_isomer_edges(family, t, budget=lateral_match_budget)

    def enumerate_coproduct(producer: CoproductProducer, t: Molecule):
        def compute():
            enum = producer.enumerate(t, budget=coproduct_match_budget)
            return enum.edges, enum.exhaustive

        if expansion_cache is not None:
            return expansion_cache._reuse(
                ("coproduct", producer, t, coproduct_match_budget), (t,), compute,
            )
        return compute()

    def _branch(step: ExperimentStep, t: Molecule, depth: int, hops_left: int, cop_left: int,
                ancestors: frozenset[str]):
        """Yield every completed route that ends in ``step`` (which makes ``t``), recursing linearly to make a
        single still-missing precursor.  Shared by the scission, lateral AND coproduct branches -- the ISSUE-124
        ancestor guard (the rank-flat/reversible safety net) and the linear-expansion rule are identical for all
        three; the caller has already decremented ``hops_left`` / ``cop_left`` for the event type it is taking, so
        ``_branch`` just threads the remaining budgets down."""
        nonlocal depth_truncated
        distinct: dict[str, Molecule] = {}
        for m in step.reactants:
            distinct.setdefault(_ident(m), m)
        # ISSUE-124: a precursor equal to one of this branch's OWN non-stock ancestors is a self-referential
        # (cyclic) dependency -- REFUSE it (never treat it as available).  Under pure W1 scission an ancestor can
        # never reappear; with a rank-flat lateral hop it CAN (a Cope inverse A->B->A), so this guard is what cuts
        # the inverse cycle rather than merely letting the hop budget bound it.  (A coproduct event cannot close a
        # cycle at all -- cop_left strictly decreases and never resets -- but the guard covers it uniformly.)
        if any(k in ancestors and k not in on_hand for k in distinct):
            return
        missing = [m for k, m in distinct.items() if k not in on_hand]
        if not missing:
            yield ExperimentRoute.of(step)
        elif len(missing) == 1 and depth < max_depth:
            for sub in routes_making(missing[0], depth + 1, hops_left, cop_left, ancestors | {_ident(t)}):
                yield ExperimentRoute.of(*sub.steps, step)
        elif len(missing) == 1:
            depth_truncated += 1
        # len(missing) >= 2 is a convergent (DAG) boundary, not a depth limit -- not this linear search's job.

    def routes_making(t: Molecule, depth: int, hops_left: int, cop_left: int, ancestors: frozenset[str]):
        nonlocal expansions_attempted, incomplete_expansions, lateral_match_truncated, lateral_hops_truncated
        nonlocal coproduct_match_truncated, coproduct_events_truncated, coproduct_events_considered
        nonlocal nodes_visited, scission_events_considered, lateral_events_considered
        nodes_visited += 1
        if depth > max_depth:
            return
        expansions_attempted += 1
        _refuse_charged_target(t)   # neutral-only search: a charged species is a model-boundary refusal
        # -- SCISSION events (the inherited W1 rank-descending grammar; atom_count strictly drops) --
        cleavages, complete = enumerate_scissions(t)
        if not complete:
            incomplete_expansions += 1
        for et in cleavages:
            scission_events_considered += 1
            cs = et.transform
            step = ExperimentStep.from_transform(cs, envelope=_conditions_for(cs))
            yield from _branch(step, t, depth, hops_left, cop_left, ancestors)
        # -- CONNECTED_LATERAL events (rank-flat; atom_count equal, consume one hop) --
        if hops_left > 0:
            for family in lateral_families:
                edges, fam_complete = enumerate_lateral(family, t)
                if not fam_complete:
                    lateral_match_truncated += 1
                for edge in edges:
                    lateral_events_considered += 1
                    # the forget()-FREE path (#123): envelope=None, so a lateral edge never enters the decompiler.
                    step = ExperimentStep.from_transform(edge, envelope=None)
                    yield from _branch(step, t, depth, hops_left - 1, cop_left, ancestors)
        elif lateral_families and lateral_hops > 0:
            # laterals were ENABLED (lateral_hops>0) but this branch spent them all, yet a deeper node could still
            # have a lateral successor -- an honest declared-bound truncation, the lateral analogue of depth_truncated
            # (we do NOT enumerate the successors; recording the possibility keeps `complete` from over-claiming).
            # When lateral_hops==0 the user opted OUT of laterals, so scission-only IS their complete grammar and
            # we never pay to probe (search_event_routes(..., lateral_hops=0) then matches the search_routes grammar).
            # We MUST read each family's completeness flag, not merely whether it found edges: a budget-truncated
            # enumeration that returns ZERO edges is NOT evidence of "no successor" -- trusting its emptiness would let
            # `complete` over-claim over a silently-cut node (an evil-morty finding; today only an accident of
            # enumeration cost -- edge-found-before-complete -- keeps it honest, and honesty must not rest on an
            # unasserted accident).  So a truncated probe flags lateral_match_truncated (fail-closed INCOMPLETE) even
            # when it found nothing; a non-empty probe flags the hop truncation.  No early break -- skipping a later
            # family would skip reading its flag.
            found_successor = False
            for family in lateral_families:
                edges, fam_complete = enumerate_lateral(family, t)
                if not fam_complete:
                    lateral_match_truncated += 1
                if edges:
                    found_successor = True
            if found_successor:
                lateral_hops_truncated += 1
        # -- INTRAMOLECULAR_COPRODUCT events (rank-INCREASING; the coproduct budget drops) --
        # Each producer proves its own certificate at construction + reports exhaustiveness; the oracle recognises
        # the emitted step independently (lactonization = 25th class).  Like a lateral, a type-3 edge is a typed
        # event, so it takes the forget()-FREE path (envelope=None): it never enters the W1 scission decompiler.
        # The producers are a closed, pre-sorted registry (default = lactonization alone); all draw on the ONE
        # cop_left budget, so the loop never loosens the termination measure -- it only widens the fan-out per node.
        if cop_left > 0:
            for producer in coproduct_producers:
                edges, exhaustive = enumerate_coproduct(producer, t)
                if not exhaustive:
                    coproduct_match_truncated += 1    # a truncated candidate-site scan cannot feed a COMPLETE receipt
                for edge in edges:
                    coproduct_events_considered += 1
                    step = ExperimentStep.from_transform(edge, envelope=None)
                    yield from _branch(step, t, depth, hops_left, cop_left - 1, ancestors)
        elif max_coproduct_events > 0:
            # coproduct events were ENABLED but this branch spent them all, yet a deeper node could still have a
            # type-3 successor -- the coproduct analogue of lateral_hops_truncated (fail-closed INCOMPLETE).  When
            # max_coproduct_events==0 the user opted OUT, so we never pay to probe.  The enumeration REPORTS its own
            # exhaustiveness, so a non-exhaustive probe flags coproduct_match_truncated even if it found nothing --
            # honesty must not rest on the unasserted accident that a cut scan happened to return no edges.
            found_coproduct_successor = False
            for producer in coproduct_producers:
                edges, exhaustive = enumerate_coproduct(producer, t)
                if not exhaustive:
                    coproduct_match_truncated += 1
                if edges:
                    found_coproduct_successor = True
            if found_coproduct_successor:
                coproduct_events_truncated += 1

    for route in routes_making(target, 1, lateral_hops, max_coproduct_events, frozenset()):
        candidates_emitted += 1
        if route.digest in seen_routes:
            continue                                   # repeated-state: distinct histories, same route -> dedup
        if len(seen_routes) == max_routes:
            result_limit_saturated = True
            break
        seen_routes[route.digest] = route

    routes = tuple(seen_routes.values())
    return EventRouteSearchResult(
        EVENT_ROUTE_SEARCH_RESULT_SCHEMA, routes,
        _receipt(expansions=expansions_attempted, incomplete=incomplete_expansions,
                 lat_trunc=lateral_match_truncated, cop_match_trunc=coproduct_match_truncated,
                 depth_trunc=depth_truncated, hops_trunc=lateral_hops_truncated,
                 cop_events_trunc=coproduct_events_truncated, result_sat=result_limit_saturated,
                 results=len(routes), nodes=nodes_visited, scission_ev=scission_events_considered,
                 lateral_ev=lateral_events_considered, cop_ev=coproduct_events_considered,
                 emitted=candidates_emitted),
        False,
    )
