"""OPERATION XXIII -- the versioned 2.0 simulation-API CANDIDATE (RESEARCH-ONLY).

    API_VERSION = "smartchem-sim-2.0a0-research"

READ THIS FIRST, PLAINLY: this module is NOT a stable API.  It is NOT in the wheel (it lives under ``experiments/``),
it is NOT covered by COMPATIBILITY.md, and any name, field or wire shape here may change or vanish without notice.
It is a research candidate for the OPERATION XXII §9 consumer surface (docs/research/OPERATION_XXII_2_0_API_GATE.md),
built ON TOP of the public behaviour of ``unified_chemical_world`` (build_unified_world, model_identity,
evidence_identity, the XX-4 restitch) and ``general_coupled`` (CoupledWorld.integrate + CoupledReceipt).  It does not
modify either.  (Ugh, yes, the disclaimer is long.  It's supposed to be.  Nobody gets to pip-install this by accident.)

THE SURFACE (the 9-point gate, research edition):
    SimulationSpec  = ModelSpec (world builder + UnifiedParams)
                    + initial inventories (one SpeciesInventory per (compartment, species), PHASE EXPLICIT per species)
                    + BoundarySchedule (ordered BoundaryPhase: duration_s, n_steps, transport_mode, vented|sealed)
                    + SolverOptions (scheme / rtol / atol / n_samples)
                    + Provenance (every constant/parameter: value, unit, source, tier SOURCED|DERIVED|ASSUMED) --
                      DERIVED by the spec from the params, never accepted from the caller (a label is not a binding).
    run(spec) -> SimulationResult  = immutable sampled Frames + per-phase PhaseReceipts + StitchEvents + identities.

THE FIVE LAYERS -- kept SEPARATE on purpose, because every one of them is a different kind of claim:
    1. EXACT CONSERVATION     -- a STRUCTURAL LAW: E.N = 0 holds for every declared reaction at construction, in exact
                                 integer arithmetic.  ``structural_conservation_check`` re-derives it here, from the
                                 built world's own species compositions.  It is a theorem about the declaration, not
                                 a property of any trajectory.
    2. NUMERICAL CONSERVATION -- ERROR-BOUNDED RECEIPT VERDICTS (per-component VERIFIED_WITHIN_RESOLUTION / VIOLATED /
                                 NUMERICALLY_UNRESOLVED_AT_REQUESTED_SCALE), measured by the integrator over every
                                 accepted step.  A verdict about a computation, not about chemistry.
    3. RATE-LAW IDENTITY      -- certified ONLY relative to the audited authority (general_kernel's closed audit
                                 table); we surface ``execution_identity_basis`` verbatim and never upgrade it.
    4. CALIBRATION            -- an EMPIRICAL claim.  Nothing here is calibrated: k_diss / kLa / k_export / k_valve are
                                 ASSUMED and the dynamic claim tier is capped accordingly.
    5. VISUAL OUTPUT          -- a PROJECTION of these frames.  Never evidence.  Nothing a renderer draws can flow
                                 back into a Frame, a receipt or an identity (frames are frozen; there is no write
                                 path).

COMPOSITION LAWS (what holds and what does NOT -- tested in tests/test_sim_api_v2alpha.py):
    (a) PHASE CONCATENATION holds: run([p1, p2]) == run([p1]) then run([p2]) from p1's STITCHED final state, up to
        (and including) the recorded stitch events.  The integrator is deterministic and re-projects its initial
        state, so the equality is bitwise.
    (b) TIME-SPLITTING is NOT a monoid homomorphism in general.  Cutting [0, T] into two phases is exact only up to the
        re-projection roundoff when the cut lands on the macro-step grid at an unchanged dt; when the pieces carry
        their own n_steps (so dt changes) the results differ by the O(dt) operator-splitting error, which SHRINKS
        under refinement but is NOT zero.  We do NOT claim a functor for numerical dynamics.
    (c) OBSERVER INVARIANCE holds: n_samples (frame cadence) changes neither the final state nor any receipt verdict
        (XX-3: verification cadence is split from sampling cadence).  The RUN identity therefore excludes n_samples;
        the cadence lives in a separate OBSERVATION identity.

WHAT A SimulationResult BINDS, AND THE IN-PROCESS TRUST BOUNDARY (XXV red-team, finding 5):
    * identities <-> spec: SimulationResult.__post_init__ recomputes spec_identities(spec) and REFUSES a result whose
      carried model/run/evidence/observation identities differ.  ``dataclasses.replace(legacy_result, spec=molar_spec)``
      therefore raises instead of re-deriving a molar ladder over legacy frames.
    * rung 1 <-> frames: for every phase whose rebuilt world declares NO boundary (nothing enters or leaves), the
      conserved-component totals recomputed from each sampled frame must stay within that phase receipt's declared
      component tolerance of the phase's declared start; otherwise rung 1 does not hold, whatever the receipt says.
    * NOT bound (trusted in-process): frames themselves are not re-integrated -- a caller who replaces frames AND
      receipts together with a self-consistent, conserving forgery under the SAME spec is not detected; an OPEN phase
      (any boundary) has no frames-only ledger (the integrated external flux lives only in the receipt), so its
      material-balance verdict is the receipt's; the receipt's tolerance, execution-identity, resolution and
      positivity fields are taken as recorded.  Only run() is the trusted constructor; a result built or edited
      elsewhere carries these checks and nothing more.
"""
from __future__ import annotations

import hashlib
import json
import math
from dataclasses import dataclass, field
from types import MappingProxyType

from experiments.sandbox_foundation import admissibility as _adm
from experiments.sandbox_foundation.carbonate_equilibrium import KH_CO2_25C, R_GAS_L_ATM
from experiments.sandbox_foundation.claim_tiers import ASSUMED_PARAMETER, weakest
from experiments.sandbox_foundation.coupled_equilibrium import (
    K1_CARBONIC_25C,
    K2_CARBONIC_25C,
    KA_ACETIC_25C,
    KW_25C,
)
from experiments.sandbox_foundation.general_coupled import _canon_num, _species_key
from experiments.sandbox_foundation.solid_bicarbonate import KSP_NAHCO3_25C
from experiments.sandbox_foundation.standard_state import (
    ActivityBasis,
    StandardStateVerdict,
)
from experiments.sandbox_foundation.unified_chemical_world import (
    Phase_,
    UnifiedParams,
    _build_species,
    _component_totals,
    _require_params,
    _restitch,
    build_unified_world,
    evidence_identity,
    model_identity,
)

API_VERSION = "smartchem-sim-2.0a0-research"

#: provenance tiers (the spec-level vocabulary; DISTINCT from the claim_tiers ladder, which grades RESULTS)
PROVENANCE_TIERS = ("SOURCED", "DERIVED", "ASSUMED")
TRANSPORT_MODES = ("closed", "membrane", "bulk")
SCHEMES = ("lie", "strang")

LAYERS = MappingProxyType({
    "exact_conservation": "STRUCTURAL LAW: E.N = 0 per declared reaction, exact integers, at construction",
    "numerical_conservation": "ERROR-BOUNDED RECEIPT VERDICTS per component, measured over every accepted step",
    "rate_law_identity": "CERTIFIED ONLY RELATIVE TO THE AUDITED AUTHORITY (execution_identity_basis, verbatim)",
    "calibration": "EMPIRICAL CLAIM -- none made here: every dynamic coefficient is ASSUMED",
    "visual_output": "PROJECTION of frames -- never evidence; no write path back into the model",
})


class SimulationSpecError(ValueError):
    """A SimulationSpec that cannot be run as declared.  Raised at construction, never silently defaulted."""


# ============================================================ the spec
@dataclass(frozen=True)
class SpeciesInventory:
    """One initial inventory entry.  ``phase`` is EXPLICIT (aqueous | gas | solid | pure_liquid) and must match the
    declared species' phase -- a caller cannot put 'CO2(g)' in a liquid cell or call NaHCO3(s) aqueous."""
    compartment: str
    species: str
    phase: str
    amount_mol: float


@dataclass(frozen=True)
class BoundaryPhase:
    """One phase of the boundary schedule: how long, how finely, and what the boundary IS during it."""
    name: str
    duration_s: float
    n_steps: int
    transport_mode: str = "closed"     # A<->B mechanism: closed | membrane | bulk
    vented: bool = True                # True = open vessel (CO2 export boundary on the gas); False = sealed headspace

    @property
    def sealed(self) -> bool:
        return not self.vented


@dataclass(frozen=True)
class BoundarySchedule:
    phases: tuple                      # (BoundaryPhase, ...), ordered


@dataclass(frozen=True)
class SolverOptions:
    scheme: str = "strang"
    rtol: float = 1e-10
    atol: float = 1e-14
    n_samples: int | None = None       # frames per phase (None = every macro-step).  Observation only (law c).


@dataclass(frozen=True)
class ProvenanceEntry:
    name: str
    value: float
    unit: str
    source: str
    tier: str                          # SOURCED | DERIVED | ASSUMED
    detail: str = ""                   # the underlying SourcedConstant status/caveat, when there is one


@dataclass(frozen=True)
class Provenance:
    entries: tuple                     # (ProvenanceEntry, ...)

    def by_name(self) -> dict:
        return {e.name: e for e in self.entries}

    def assumed(self) -> tuple:
        return tuple(e for e in self.entries if e.tier == "ASSUMED")


@dataclass(frozen=True)
class ModelSpec:
    """The model inputs: WHICH world builder, with WHICH parameters.  One builder is registered today (the unified
    vinegar/bicarbonate world); the registry is the seam where a second chemistry consumer would plug in."""
    world: str = "unified_vinegar_bicarbonate"
    params: UnifiedParams = field(default_factory=UnifiedParams)


def _sc_entry(const, *, name: str) -> ProvenanceEntry:
    status = const.status
    tier = {"SOURCED": "SOURCED", "DERIVED": "DERIVED", "EXACT": "SOURCED"}.get(status, "ASSUMED")
    detail = f"SourcedConstant status={status}" + ("; exact by definition" if status == "EXACT" else "")
    if const.note:
        detail += f"; {const.note}"
    return ProvenanceEntry(name, float(const.value), const.units, const.source, tier, detail)


def derive_provenance(params: UnifiedParams) -> Provenance:
    """Every constant and parameter the unified world actually executes with, tiered.  Derived from the params and
    the sourced-constant objects themselves -- the caller never supplies a tier."""
    assumed = "ASSUMED synthetic coefficient (CALIBRATION_REQUIRED per apparatus) -- unified_chemical_world.UnifiedParams"
    scen = "declared scenario geometry/condition (caller input, not a physical constant)"
    entries = (
        _sc_entry(KA_ACETIC_25C, name="Ka_acetic_25C"),
        _sc_entry(K1_CARBONIC_25C, name="K1_carbonic_25C"),
        _sc_entry(K2_CARBONIC_25C, name="K2_carbonic_25C"),
        _sc_entry(KW_25C, name="Kw_25C"),
        _sc_entry(KH_CO2_25C, name="KH_CO2_25C"),
        _sc_entry(R_GAS_L_ATM, name="R_gas_L_atm"),
        _sc_entry(KSP_NAHCO3_25C, name="Qsp_NaHCO3_empirical"),
        ProvenanceEntry("k_diss", float(params.k_diss_molpLps), "mol/L/s", assumed, "ASSUMED"),
        ProvenanceEntry("kLa", float(params.kLa_per_s), "1/s", assumed, "ASSUMED"),
        ProvenanceEntry("k_export", float(params.k_export_Lps), "L/s", assumed, "ASSUMED"),
        ProvenanceEntry("k_valve", float(params.k_valve_Lps), "L/s", assumed + " (membrane k / bulk Q)", "ASSUMED"),
        ProvenanceEntry("V_A", float(params.V_A_L), "L", scen, "ASSUMED"),
        ProvenanceEntry("V_B", float(params.V_B_L), "L", scen, "ASSUMED"),
        ProvenanceEntry("V_gas", float(params.V_gas_L), "L", scen, "ASSUMED"),
        ProvenanceEntry("temperature", float(params.temperature_K), "K", scen + "; must sit in the 25 C domain",
                        "ASSUMED"),
    )
    for e in entries:
        if e.tier not in PROVENANCE_TIERS:
            raise SimulationSpecError(f"provenance tier {e.tier!r} for {e.name!r} is not one of {PROVENANCE_TIERS}")
    return Provenance(entries)


def _species_catalog(world: str = "unified_vinegar_bicarbonate") -> dict:
    """{name: kernel Species} for a registered world's shared species objects."""
    return _builder(world).species_catalog()


# ============================================================ XXIV-4 the world-builder registry
# Through XXIII one builder was registered and the run path called the vinegar world's functions directly, so the
# "registry" was a name check in front of hard-wired chemistry.  The run path is now written against a WorldBuilder
# protocol (species catalog, compartment roster + volumes, per-phase CoupledWorld, provenance, model/evidence identity,
# phase-topology admission) and NEVER names a chemical species.  Two genuinely distinct systems are registered:
#   unified_vinegar_bicarbonate   three compartments, fast-equilibrium projections, gas export, valves (XXIII)
#   calcite_closed_dissolution    one closed aqueous cell, calcite dissolution + 6 fast speciation reactions in Davies
#                                 activities, PHREEQC-database constants (XXIII-S4), NO equilibrium projection
# Adding a builder adds a class here; the integrator and run() stay untouched (the architectural gate).
class _UnifiedBuilder:
    name = "unified_vinegar_bicarbonate"
    params_type = UnifiedParams

    def require_params(self, params) -> None:
        _require_params(params)

    def provenance(self, params) -> Provenance:
        return derive_provenance(params)

    def species_catalog(self) -> dict:
        sp = _build_species()
        return {x.name: x for x in sp.__dict__.values()}

    def compartment_species(self) -> dict:
        return _compartment_species()

    def volumes(self, params) -> dict:
        return {"A": params.V_A_L, "B": params.V_B_L, "gas": params.V_gas_L}

    def validate_phase(self, phase) -> None:
        return None                                           # every (transport_mode, vented) pair is modelled

    def phase_world(self, params, species_ns, phase):
        return build_unified_world(params, species_ns, sealed=phase.sealed, transport_mode=phase.transport_mode).world

    def species_namespace(self):
        return _build_species()

    def model_identity(self, spec) -> dict:
        return {"unified_model_identity": model_identity(spec.model.params, _legacy_phases(spec.schedule))}

    def evidence_identity(self, params) -> dict:
        return {"unified_evidence_identity": evidence_identity(params)}

    def component_totals(self, state) -> dict:
        return _component_totals(state)

    def claim_rungs(self, params) -> dict:
        # XXV-1: the XXIV-2C claims carried forward unchanged in substance, now structured.  The constants' standard-
        # state basis was NOT audited for this world in XXV (calcite only); that is recorded, not implied.
        return {
            _adm.WITHIN_DECLARED_FORMULA_DOMAIN: {
                "holds": True, "reason": "DECLARED_DOMAIN_ENFORCED",
                "detail": "25 C K-set + Davies I-domain, refused outside (XIX-1C / XXIV-2A)",
                "standard_state_basis_audit": "NOT_PERFORMED"},
            _adm.COMPARED_TO_REFERENCE_IMPLEMENTATION: {
                "holds": True, "kind": "MODEL_VS_MODEL", "reason": "CARRIED_FORWARD_NOT_REAUDITED",
                "detail": "PHREEQC acetate/carbonate benchmarks (model-vs-model)"}}


#: XXIV dilute metric, corrected final-water molality (docs/research/vitriol/metrology).
#: Rounded model comparisons for the nominal XXIII-S4 benchmark only.
_RECORDED_CA_REL_DIFF = {"converted_to_molar": -7.173e-5, "as_tabulated_molal": 2.977e-3}


@dataclass(frozen=True)
class CalciteParams:
    """XXIV-4: parameters of the closed calcite-dissolution world (benchmarks/solid_equilibrium_xxiii).  Constants come
    from the SHA-pinned PHREEQC databases; the two rate scales are ASSUMED (the equilibrium state is independent of
    them, the transient is not).

    XXV-1: new scenarios default to the source-consistent molar basis.  'as_tabulated_molal' stays executable for
    replay of XXIII/XXIV receipts, and every such result is labelled LEGACY_REPLAY_BASIS_MISMATCH (not formula-domain
    valid).  The XXIII kernel default and archived JSON are preserved. New reference output uses explicit final water mass."""
    k_diss_molpLps: float = 1.0e-6
    kf_fast: float = 1.0e8
    constants_mode: str = "nominal"            # nominal (tabulated log_k) | phreeqc_effective (-analytic at 25 C)
    ionic_strength_max: float = 0.1
    allow_precipitation: bool = False
    temperature_K: float = 298.15
    standard_state_basis: str = "converted_to_molar"   # XXIV-2B: | as_tabulated_molal (legacy replay; see above)


def standard_state_verdict(params: CalciteParams) -> StandardStateVerdict:
    """The derived standard-state verdict of a calcite parameter set (refuses an undeclared basis)."""
    if type(params) is not CalciteParams or type(params.standard_state_basis) is not str:
        raise SimulationSpecError("standard_state_verdict takes CalciteParams with a declared standard_state_basis")
    try:
        return ActivityBasis(params.standard_state_basis).verdict
    except ValueError as exc:
        raise SimulationSpecError("standard_state_basis must be 'as_tabulated_molal' or 'converted_to_molar'") from exc


def _calcite_harness():
    from experiments.sandbox_foundation.benchmarks.solid_equilibrium_xxiii import (
        run_solid_equilibrium_xxiii as h,
    )
    return h


class _CalciteBuilder:
    name = "calcite_closed_dissolution"
    params_type = CalciteParams

    def require_params(self, params) -> None:
        from experiments.sandbox_foundation import admissibility as adm
        if type(params) is not CalciteParams:
            raise SimulationSpecError("calcite_closed_dissolution takes CalciteParams")
        for nm in ("k_diss_molpLps", "kf_fast", "ionic_strength_max", "temperature_K"):
            v = getattr(params, nm)
            if isinstance(v, bool) or not (isinstance(v, (int, float)) and math.isfinite(v) and v > 0):
                raise SimulationSpecError(f"{nm} must be finite and > 0")
        if params.constants_mode not in ("nominal", "phreeqc_effective"):
            raise SimulationSpecError("constants_mode must be 'nominal' or 'phreeqc_effective'")
        standard_state_verdict(params)
        if type(params.allow_precipitation) is not bool:
            raise SimulationSpecError("allow_precipitation must be a bool")
        world = self._world(params)
        bad = adm.temperature_domain_violations([(c.name, r) for c in world.compartments for r in c.system.reactions],
                                                params.temperature_K)
        if bad:                                          # XXIV-2A: refused at the spec, before anything integrates
            raise SimulationSpecError(f"SOURCE_DOMAIN_UNSUPPORTED: temperature {params.temperature_K} K is outside the "
                                      f"sourced domain of {bad[:3]}...; no validated temperature law (XXIV-2A)")

    def _world(self, params):
        from experiments.sandbox_foundation.general_coupled import CoupledWorld
        h = _calcite_harness()
        w = h.build_calcite_world(params.constants_mode, k_diss=params.k_diss_molpLps, kf=params.kf_fast,
                                  ionic_strength_max=params.ionic_strength_max,
                                  allow_precipitation=params.allow_precipitation,
                                  standard_state_basis=params.standard_state_basis)[0]
        return CoupledWorld(list(w.compartments), temperature_K=params.temperature_K)

    def provenance(self, params) -> Provenance:
        h = _calcite_harness()
        w = self._world(params)
        out = []
        for c in w.compartments:
            for r in c.system.reactions:
                law = r.rate_law
                const = getattr(law, "ksp", None) or getattr(law, "K", None)
                out.append(_sc_entry(const, name=const.name))
        assumed = "ASSUMED rate scale (equilibrium state independent of it; transient is not)"
        out += [ProvenanceEntry("k_diss", float(params.k_diss_molpLps), "mol/L/s", assumed, "ASSUMED"),
                ProvenanceEntry("kf_fast", float(params.kf_fast), "mol/L/s", assumed, "ASSUMED"),
                ProvenanceEntry("V_cell", 1.0, "L", "declared scenario geometry (harness fixes 1 L)", "ASSUMED"),
                ProvenanceEntry("ionic_strength_max", float(params.ionic_strength_max), "mol/L",
                                "declared Davies applicability limit -- an executability bound, NOT an accuracy claim",
                                "ASSUMED"),
                ProvenanceEntry("temperature", float(params.temperature_K), "K",
                                f"declared scenario condition; must equal the constants' sourced T ({h.T_K} K)",
                                "ASSUMED"),
                ProvenanceEntry("standard_state_basis", 1.0 if params.standard_state_basis == "converted_to_molar"
                                else 0.0, "flag",
                                "converted_to_molar: every log K transported molal->molar (XXIV-2B)"
                                if params.standard_state_basis == "converted_to_molar" else
                                "as_tabulated_molal: MOLAL-basis log K applied to MOLAR activities -- a DISCLOSED "
                                "standard-state mismatch (dlog K = sum(nu_aq) * log10(0.997047)), not corrected",
                                "DERIVED" if params.standard_state_basis == "converted_to_molar" else "ASSUMED")]
        return Provenance(tuple(out))

    def species_catalog(self) -> dict:
        return {x.name: x for x in _calcite_harness().calcite_species().values()}

    def compartment_species(self) -> dict:
        return {"cell": set(self.species_catalog())}

    def volumes(self, params) -> dict:
        return {"cell": 1.0}

    def validate_phase(self, phase) -> None:
        if phase.transport_mode != "closed" or phase.vented:
            raise SimulationSpecError(
                f"phase {phase.name!r}: calcite_closed_dissolution models ONE closed, CO2-free cell -- transport_mode "
                f"must be 'closed' and vented=False (an open/vented calcite system needs a sourced CO2(g) boundary "
                f"and Henry constant this builder does not declare; refused, not ignored)")

    def phase_world(self, params, species_ns, phase):
        return self._world(params)

    def species_namespace(self):
        return None

    def model_identity(self, spec) -> dict:
        p = spec.model.params
        w = self._world(p)
        from experiments.sandbox_foundation.general_coupled import _rate_law_descriptor
        return {"calcite_model_identity": {
            "params": {k: (_canon_num(v) if isinstance(v, float) else v) for k, v in p.__dict__.items()},
            "species": sorted(list(_species_key(x)) for x in self.species_catalog().values()),
            "rate_laws": [[r.name, json.loads(json.dumps(_rate_law_descriptor(r.rate_law), default=str))]
                          for c in w.compartments for r in c.system.reactions]}}

    def evidence_identity(self, params) -> dict:
        h = _calcite_harness()
        return {"calcite_evidence_identity": {
            "databases": sorted([pth.name, sha] for pth, sha in h.DB_SHA256.items()),
            "claim": "model comparison with PHREEQC using shared database sources, without empirical validation",
            # XXV-1: the verdict and the params-derived rungs are hashed, so relabelling them moves the evidence digest
            "standard_state_basis": params.standard_state_basis,
            "standard_state_verdict": standard_state_verdict(params).value,
            "claim_rungs": json.loads(json.dumps(self.claim_rungs(params)))}}

    def claim_rungs(self, params) -> dict:
        """XXV-1: rungs 2-3, computed from the params.  A legacy-basis result is never formula-domain valid."""
        verdict = standard_state_verdict(params)
        basis = params.standard_state_basis
        world = self._world(params)
        declared = _adm.source_domain([(c.name, r) for c in world.compartments for r in c.system.reactions],
                                      params.temperature_K)
        if declared.basis != basis or declared.verdict is not verdict:
            raise SimulationSpecError("SOURCE_DOMAIN: standard state of the executed constants disagrees with params")
        if verdict is StandardStateVerdict.SOURCE_CONSISTENT_MOLAR:
            domain = {"holds": True, "reason": verdict.value, "standard_state_verdict": verdict.value,
                      "standard_state_basis": basis,
                      "detail": "log K transported molal->molar for the molar activity law (XXIV-2B); "
                                "I <= ionic_strength_max (OutOfDomainError above); T = 298.15 K (refused at the spec)"}
        else:
            domain = {"holds": False, "reason": verdict.value, "standard_state_verdict": verdict.value,
                      "standard_state_basis": basis,
                      "detail": "molal-basis log K applied in a MOLAR activity law (dlog K = sum(nu_aq) * "
                                "log10(0.997047)); executable for replay of XXIII/XXIV receipts only, NOT "
                                "formula-domain valid"}
        domain["source_domain"] = declared.label
        if params.constants_mode != "nominal":
            ref = {"holds": False, "kind": "MODEL_VS_MODEL", "reason": "NOT_COMPARED_FOR_THIS_CONFIGURATION",
                   "detail": f"no recorded PHREEQC comparison for constants_mode={params.constants_mode!r} with "
                             f"standard_state_basis={basis!r}"}
        else:
            ok = verdict is StandardStateVerdict.SOURCE_CONSISTENT_MOLAR
            ref = {"holds": ok, "kind": "MODEL_VS_MODEL",
                   "reason": "AGREES_WITH_REFERENCE_XXIII_S4" if ok else verdict.value,
                   "scope": "RECORDED_XXIII_S4_BENCHMARK",
                   "metric": "Ca(mol/L) / (PHREEQC Ca(mol/kg final water) * 0.997047 kg/L) - 1",
                   "recorded_Ca_rel_diff": _RECORDED_CA_REL_DIFF[basis],
                   "detail": "Recorded PHREEQC comparison for calcite in CO2-free water at 25 C, "
                             "using the dilute pure-water factor. Other scenarios require separate comparisons" +
                             ("." if ok else ". Legacy replay uses mismatched standard states.")}
        return {_adm.WITHIN_DECLARED_FORMULA_DOMAIN: domain, _adm.COMPARED_TO_REFERENCE_IMPLEMENTATION: ref}

    def component_totals(self, state) -> dict:
        tot = {}
        for _c, inv in state.items():
            for sp, n in inv.items():
                for el, cnt in sp.composition:
                    tot[el] = tot.get(el, 0.0) + cnt * float(n)
                tot["charge"] = tot.get("charge", 0.0) + sp.charge * float(n)
        return tot


_BUILDERS = {b.name: b for b in (_UnifiedBuilder(), _CalciteBuilder())}
_WORLD_BUILDERS = frozenset(_BUILDERS)


def _builder(world: str):
    if world not in _BUILDERS:
        raise SimulationSpecError(f"unknown world builder {world!r}; registered: {sorted(_BUILDERS)}")
    return _BUILDERS[world]


@dataclass(frozen=True)
class SimulationSpec:
    model: ModelSpec
    initial: tuple                         # (SpeciesInventory, ...)
    schedule: BoundarySchedule
    solver: SolverOptions = field(default_factory=SolverOptions)
    provenance: Provenance = field(init=False)   # DERIVED -- never caller-supplied (a label is not a binding)

    def __post_init__(self):
        # fail closed on everything we can check before integrating -- a spec either runs as declared or is refused
        b = _builder(self.model.world)
        try:
            b.require_params(self.model.params)
        except SimulationSpecError:
            raise
        except ValueError as exc:          # OutOfSourceDomainError is a ValueError too; re-typed, message kept
            raise SimulationSpecError(str(exc)) from exc
        _validate_schedule(self.schedule)
        for ph in self.schedule.phases:
            b.validate_phase(ph)
        _validate_solver(self.solver)
        _validate_initial(self.initial, self.model.world)
        object.__setattr__(self, "provenance", b.provenance(self.model.params))


def _validate_schedule(schedule) -> None:
    if type(schedule) is not BoundarySchedule or not isinstance(schedule.phases, tuple) or not schedule.phases:
        raise SimulationSpecError("schedule must be a BoundarySchedule with a non-empty tuple of BoundaryPhase")
    names = set()
    for p in schedule.phases:
        if type(p) is not BoundaryPhase:
            raise SimulationSpecError(f"every phase must be a BoundaryPhase (got {type(p).__name__})")
        if p.name in names:
            raise SimulationSpecError(f"duplicate phase name {p.name!r}")
        names.add(p.name)
        if isinstance(p.duration_s, bool) or not (isinstance(p.duration_s, (int, float))
                                                  and math.isfinite(p.duration_s) and p.duration_s > 0):
            raise SimulationSpecError(f"phase {p.name!r}: duration_s must be finite and > 0")
        if isinstance(p.n_steps, bool) or not (isinstance(p.n_steps, int) and p.n_steps >= 1):
            raise SimulationSpecError(f"phase {p.name!r}: n_steps must be an int >= 1")
        if p.transport_mode not in TRANSPORT_MODES:
            raise SimulationSpecError(f"phase {p.name!r}: transport_mode must be one of {TRANSPORT_MODES}")
        if type(p.vented) is not bool:
            raise SimulationSpecError(f"phase {p.name!r}: vented must be a bool")


def _validate_solver(s) -> None:
    if type(s) is not SolverOptions:
        raise SimulationSpecError("solver must be a SolverOptions")
    if s.scheme not in SCHEMES:
        raise SimulationSpecError(f"scheme must be one of {SCHEMES} (monolithic is undefined with a projection)")
    for nm in ("rtol", "atol"):
        v = getattr(s, nm)
        if isinstance(v, bool) or not (isinstance(v, (int, float)) and math.isfinite(v) and v > 0):
            raise SimulationSpecError(f"{nm} must be finite and > 0")
    if s.n_samples is not None and (isinstance(s.n_samples, bool) or not isinstance(s.n_samples, int)
                                    or s.n_samples < 1):
        raise SimulationSpecError("n_samples must be None or an int >= 1")


def _validate_initial(initial, world: str = "unified_vinegar_bicarbonate") -> None:
    if not isinstance(initial, tuple):
        raise SimulationSpecError("initial must be a tuple of SpeciesInventory")
    cat = _species_catalog(world)
    allowed = _builder(world).compartment_species()
    seen = set()
    for inv in initial:
        if type(inv) is not SpeciesInventory:
            raise SimulationSpecError(f"initial entries must be SpeciesInventory (got {type(inv).__name__})")
        if inv.species not in cat:
            raise SimulationSpecError(f"unknown species {inv.species!r}; declared: {sorted(cat)}")
        declared_phase = cat[inv.species].phase.value
        if inv.phase != declared_phase:
            raise SimulationSpecError(f"species {inv.species!r} is declared {declared_phase!r}, not {inv.phase!r} -- "
                                      f"phase is part of chemical identity and is never coerced")
        if inv.compartment not in allowed:
            raise SimulationSpecError(f"unknown compartment {inv.compartment!r}; declared: {sorted(allowed)}")
        if inv.species not in allowed[inv.compartment]:
            raise SimulationSpecError(f"species {inv.species!r} does not live in compartment {inv.compartment!r}")
        key = (inv.compartment, inv.species)
        if key in seen:
            raise SimulationSpecError(f"duplicate initial inventory for {key}")
        seen.add(key)
        v = inv.amount_mol
        if isinstance(v, bool) or not (isinstance(v, (int, float)) and math.isfinite(v) and v >= 0):
            raise SimulationSpecError(f"initial amount for {key} must be a finite mol value >= 0 (got {v!r})")


def _compartment_species() -> dict:
    """{compartment: set(species name)} as the unified world declares them (built once, mode-independent)."""
    b = build_unified_world(UnifiedParams(), _build_species(), sealed=True, transport_mode="closed")
    return {c.name: {s.name for s in c.system.species} for c in b.world.compartments}


# ============================================================ result types (all frozen; no write path)
def _freeze_map(d) -> MappingProxyType:
    return MappingProxyType({k: (_freeze_map(v) if isinstance(v, dict) else v) for k, v in d.items()})


@dataclass(frozen=True)
class Frame:
    """ONE immutable sampled observation.  ``amounts`` maps (compartment, species name) -> mol (the CANONICAL state);
    ``derived`` maps compartment -> the equilibrium solver's AUTHORITATIVE derived scalars (pH_activity, ...) captured
    from the projection that produced this sample.  Read-only by construction (MappingProxyType)."""
    api_version: str
    index: int
    time_s: float                      # global clock
    phase: str
    phase_index: int
    phase_time_s: float                # clock within the phase
    amounts: MappingProxyType
    derived: MappingProxyType

    def amount(self, compartment: str, species: str) -> float:
        return self.amounts[(compartment, species)]


@dataclass(frozen=True)
class PhaseReceipt:
    """The frozen, renderer-neutral projection of one phase's CoupledReceipt (numerical + scientific)."""
    phase: str
    admitted_tier: str
    structural_tier: str
    declared_kinetic_tier: str
    material_balance_closed: bool
    positivity_held: bool
    positivity_verdict: str
    positivity_resolution_limited: bool
    negative_minima: MappingProxyType
    min_inventory: float
    component_resolution: MappingProxyType
    component_max_residual: MappingProxyType
    component_tolerance: MappingProxyType
    external_flux: MappingProxyType          # {component: integrated E.q_ext over the phase} (the XVIII-3 ledger)
    raw_material_change: MappingProxyType
    reservoir_exchange: MappingProxyType
    charge_balance_claim: str
    execution_identity_certified: bool
    execution_identity_basis: str            # verbatim from the integrator -- never upgraded here
    numerically_unresolved_components: tuple
    caveats: tuple
    source_domain: str = "UNVERIFIED"
    standard_state_basis: str | None = None
    standard_state_verdict: StandardStateVerdict | None = None


@dataclass(frozen=True)
class StitchEvent:
    """An explicit numerical adjustment applied when a phase's final state is re-packed (XX-4 restitch): a negative
    inventory within the roundoff budget clamped to 0.  A numerical event -- NOT chemistry, NOT boundary flux."""
    after_phase: str
    time_s: float
    compartment: str
    species: str
    added_mol: float
    budget_mol: float
    element_impact: MappingProxyType
    charge_impact: float


@dataclass(frozen=True)
class SimulationResult:
    api_version: str
    spec: SimulationSpec
    frames: tuple                            # (Frame, ...)
    receipts: tuple                          # (PhaseReceipt, ...), one per phase
    stitch_events: tuple                     # (StitchEvent, ...)
    stitched_final: MappingProxyType         # (compartment, species) -> mol after the LAST phase's restitch
    structural_conservation: MappingProxyType
    admitted_tier: str                       # weakest over the phase receipts
    identities: MappingProxyType             # model / run / evidence / observation (dicts + digests)
    layers: MappingProxyType = LAYERS
    # XXIV-2C the four claim rungs, kept separate.  XXV-1: COMPUTED from spec + structural law + receipts, never
    # caller-supplied (init=False), so a result cannot carry a ladder its own inputs do not support.
    validation_ladder: MappingProxyType = field(init=False)

    def __post_init__(self):
        # identities are BOUND to the spec: a result whose carried identities are not spec_identities(spec) is refused,
        # so a relabelled spec cannot buy a ladder its frames and evidence identity do not support
        if type(self.spec) is not SimulationSpec:
            raise SimulationSpecError("SimulationResult.spec must be a SimulationSpec")
        if _plain(self.identities) != _plain(spec_identities(self.spec)):
            raise SimulationSpecError("IDENTITY_SPEC_MISMATCH: the carried model/run/evidence/observation identities "
                                      "are not those of this spec; a result cannot be re-labelled with another spec")
        object.__setattr__(self, "validation_ladder", _freeze_map(
            compute_validation_ladder(self.spec, self.structural_conservation, self.receipts, self.frames)))

    @property
    def final_frame(self) -> Frame:
        return self.frames[-1]


# ============================================================ identities
def _digest(obj) -> str:
    return hashlib.sha256(json.dumps(obj, sort_keys=True, allow_nan=False).encode()).hexdigest()


def _legacy_phases(schedule: BoundarySchedule) -> tuple:
    """Map onto the flagship Phase_ so model_identity/evidence_identity are REUSED, not re-implemented.  The legacy
    topology encodes only valve_open (membrane) + sealed, so the v2 identity ALSO binds the full transport mode."""
    return tuple(Phase_(p.name, valve_open=(p.transport_mode != "closed"), sealed=p.sealed,
                        duration_s=float(p.duration_s), n_steps=int(p.n_steps)) for p in schedule.phases)


def spec_identities(spec: SimulationSpec) -> dict:
    """MODEL (physics + boundary topology), RUN (model + initial value problem + solver, NOT the frame cadence),
    EVIDENCE (provenance/scope), OBSERVATION (frame cadence only).  All lossless (float.hex) and JSON-canonical."""
    params = spec.model.params
    b = _builder(spec.model.world)
    model = {
        "api_version": API_VERSION,
        "world": spec.model.world,
        **b.model_identity(spec),                                         # unified: reused verbatim (XXIII digests)
        "phase_topology_v2": [[p.name, p.transport_mode, bool(p.vented)] for p in spec.schedule.phases],
    }
    cat = _species_catalog(spec.model.world)
    run_ = {
        "model": model,
        "initial_inventories": sorted([inv.compartment, list(_species_key(cat[inv.species])), _canon_num(inv.amount_mol)]
                                      for inv in spec.initial),
        "schedule": [[p.name, _canon_num(p.duration_s), int(p.n_steps)] for p in spec.schedule.phases],
        "solver": {"scheme": spec.solver.scheme, "rtol": _canon_num(spec.solver.rtol),
                   "atol": _canon_num(spec.solver.atol)},
    }
    evidence = {
        **b.evidence_identity(params),                                     # unified: reused verbatim
        "provenance": [[e.name, _canon_num(e.value), e.unit, e.tier, e.source] for e in spec.provenance.entries],
    }
    observation = {"run_digest": _digest(run_), "n_samples": spec.solver.n_samples}
    return {
        "model": model, "run": run_, "evidence": evidence, "observation": observation,
        "model_digest": _digest(model), "run_digest": _digest(run_),
        "evidence_digest": _digest(evidence), "observation_digest": _digest(observation),
    }


# ============================================================ layer 1: the structural law, re-derived exactly
def structural_conservation_check(world) -> dict:
    """E.N = 0 for every declared reaction of every compartment, recomputed here in EXACT integer arithmetic from the
    species compositions (the kernel already refuses an unbalanced reaction at ChemicalSystem construction; this is
    the independent re-derivation that the API surfaces, not a trajectory measurement)."""
    out = {}
    for c in world.compartments:
        for r in c.system.reactions:
            bal = {}
            for s, coeff in r.stoich:
                for el, cnt in s.composition:
                    bal[el] = bal.get(el, 0) + coeff * cnt
                bal["charge"] = bal.get("charge", 0) + coeff * s.charge
            out[f"{c.name}:{r.name}"] = all(v == 0 for v in bal.values())
    return {"law": "E.N == 0 (exact integers)", "reactions": out, "holds": all(out.values())}


# ============================================================ XXV-1 the computed claim ladder
def _frame_state(frame, cat: dict) -> dict:
    state = {}
    for (c, s), v in frame.amounts.items():
        state.setdefault(c, {})[cat[s]] = float(v)
    return state


def frames_conservation_check(spec: SimulationSpec, receipts, frames) -> dict:
    """XXV red-team (5): rung 1 re-checked from the FRAMES wherever the frames alone can decide it.

    For each phase whose rebuilt world declares no boundary, every sampled frame's conserved-component totals must lie
    within the phase receipt's ``component_tolerance`` of the phase's DECLARED start -- spec.initial for phase 0, the
    restitch of the previous phase's final frame afterwards (the exact state run() integrated from, and the baseline
    the integrator's own ledger uses).  An OPEN phase is reported OPEN_BOUNDARY_RECEIPT_TRUSTED: its ledger needs the
    integrated external flux, which only the receipt carries.  Anything that cannot be checked fails closed."""
    phases = spec.schedule.phases
    rc = tuple(receipts)
    verdicts = {}
    try:
        b = _builder(spec.model.world)
        cat = _species_catalog(spec.model.world)
        vols = b.volumes(spec.model.params)
        fr = tuple(frames)
        if len(rc) != len(phases) or any(type(f) is not Frame for f in fr) or \
                any(f.phase_index not in range(len(phases)) for f in fr):
            return {"holds": False, "reason": "FRAMES_OR_RECEIPTS_DO_NOT_MATCH_THE_SCHEDULE", "phases": {}}
        declared = _initial_state_dict(spec, cat)
        for k, ph in enumerate(phases):
            pf = [f for f in fr if f.phase_index == k]
            if not pf:
                verdicts[ph.name] = "NO_FRAMES"
                break
            world = build_phase_world(spec, ph)
            if world.boundaries:
                verdicts[ph.name] = "OPEN_BOUNDARY_RECEIPT_TRUSTED"
            else:
                ref = b.component_totals(declared)
                tol = rc[k].component_tolerance
                verdict = "CONSTANT_WITHIN_DECLARED_TOLERANCE"
                totals = [b.component_totals(_frame_state(f, cat)) for f in pf]
                for comp in world.conserved_components:
                    t = tol.get(comp) if hasattr(tol, "get") else None
                    if isinstance(t, bool) or not isinstance(t, (int, float)) or not (math.isfinite(t) and t >= 0):
                        verdict = "TOLERANCE_MISSING"
                        break
                    drift = max(abs(tt.get(comp, 0.0) - ref.get(comp, 0.0)) for tt in totals)
                    if not drift <= t:
                        verdict = "DRIFT_EXCEEDS_DECLARED_TOLERANCE"
                        break
                verdicts[ph.name] = verdict
            declared, _ct, _cm, violations, _adj = _restitch(_frame_state(pf[-1], cat), vols)
            if violations:                                  # run() refuses such a phase; a result cannot carry one
                verdicts[ph.name] = "REAL_POSITIVITY_EXCURSION_AT_STITCH"
                break
    except Exception as exc:                                # unverifiable is not verified
        return {"holds": False, "reason": f"FRAMES_UNVERIFIABLE: {type(exc).__name__}", "phases": verdicts}
    ok = len(verdicts) == len(phases) and all(
        v in ("CONSTANT_WITHIN_DECLARED_TOLERANCE", "OPEN_BOUNDARY_RECEIPT_TRUSTED") for v in verdicts.values())
    return {"holds": ok, "reason": "FRAMES_CONSISTENT_WITH_RECEIPTS" if ok else "FRAMES_CONTRADICT_OR_CANNOT_CONFIRM",
            "phases": verdicts}


def compute_validation_ladder(spec: SimulationSpec, structural, receipts, frames) -> dict:
    """The four XXIV-2C rungs (admissibility.CLAIM_LADDER order), each {"holds": bool, "reason": str, ...}.
    Rung 1 from the exact structural law + every phase receipt + the frames-derived closed-phase re-check
    (frames_conservation_check); rungs 2-3 from the builder's claim_rungs(params); rung 4 is False here for EVERY
    builder: no qualified independent holdout exists (2.0-alpha gate NOT MET), and no builder can override it."""
    rc = tuple(receipts)
    structural_holds = bool(structural is not None and structural["holds"] is True)
    certified = bool(rc) and all(r.execution_identity_certified for r in rc)
    closed = bool(rc) and all(r.material_balance_closed and r.positivity_held
                              and not r.positivity_resolution_limited
                              and r.admitted_tier not in ("REFUSED", "OUT_OF_DOMAIN")
                              and r.structural_tier == "STRUCTURALLY_CONSERVING" for r in rc)
    unresolved = sorted({c for r in rc for c in r.numerically_unresolved_components})
    frames_ck = frames_conservation_check(spec, rc, frames)
    exe_ok = structural_holds and certified and closed and not unresolved and frames_ck["holds"]
    rung1 = {"holds": exe_ok, "reason": "STRUCTURAL_LAW_AND_CERTIFIED_RECEIPTS" if exe_ok else "EXECUTION_NOT_CERTIFIED",
             "structural_conservation_holds": structural_holds, "execution_identity_certified": certified,
             "material_balance_closed_and_positive": closed, "numerically_unresolved_components": tuple(unresolved),
             "frames_conservation": frames_ck}
    rungs = _builder(spec.model.world).claim_rungs(spec.model.params)
    domain = rungs[_adm.WITHIN_DECLARED_FORMULA_DOMAIN]
    if "standard_state_basis" in domain:
        for receipt in rc:
            if (type(receipt.standard_state_basis) is not str or type(receipt.source_domain) is not str
                    or receipt.standard_state_basis != domain["standard_state_basis"]
                    or receipt.standard_state_verdict is not StandardStateVerdict(domain["standard_state_verdict"])
                    or receipt.source_domain != domain["source_domain"]):
                raise SimulationSpecError("SOURCE_DOMAIN: phase receipt disagrees with declared standard state")
    rung4 = {"holds": False, "reason": "NO_QUALIFIED_INDEPENDENT_HOLDOUT",
             "detail": "no qualified independent holdout is registered (XXIV section 6: 2.0-alpha gate NOT MET); "
                       "model-vs-model agreement is not measurement"}
    return {_adm.NUMERICALLY_EXECUTABLE: rung1,
            _adm.WITHIN_DECLARED_FORMULA_DOMAIN: rungs[_adm.WITHIN_DECLARED_FORMULA_DOMAIN],
            _adm.COMPARED_TO_REFERENCE_IMPLEMENTATION: rungs[_adm.COMPARED_TO_REFERENCE_IMPLEMENTATION],
            _adm.EMPIRICALLY_VALIDATED_WITHIN_MEASURED_BAND: rung4}


# ============================================================ run
def _initial_state_dict(spec: SimulationSpec, cat: dict) -> dict:
    state = {c: {} for c in _builder(spec.model.world).compartment_species()}
    for inv in spec.initial:
        state.setdefault(inv.compartment, {})[cat[inv.species]] = float(inv.amount_mol)
    return state


def _phase_receipt(name: str, traj) -> PhaseReceipt:
    rc = traj.receipt
    return PhaseReceipt(
        phase=name, admitted_tier=rc.admitted_tier, structural_tier=rc.structural_tier,
        declared_kinetic_tier=rc.declared_kinetic_tier, material_balance_closed=bool(rc.material_balance_closed),
        positivity_held=bool(rc.positivity_held), min_inventory=float(rc.min_inventory),
        positivity_verdict=rc.positivity_verdict,
        positivity_resolution_limited=bool(rc.positivity_resolution_limited),
        negative_minima=_freeze_map(dict(rc.negative_minima)),
        component_resolution=_freeze_map(dict(rc.component_resolution)),
        component_max_residual=_freeze_map({k: float(v) for k, v in rc.component_max_residual.items()}),
        component_tolerance=_freeze_map({k: float(v) for k, v in rc.component_tolerance.items()}),
        external_flux=_freeze_map({k: float(v) for k, v in rc.external_flux.items()}),
        raw_material_change=_freeze_map({k: float(v) for k, v in rc.raw_material_change.items()}),
        reservoir_exchange=_freeze_map({k: float(v) for k, v in rc.reservoir_exchange.items()}),
        charge_balance_claim=rc.charge_balance_claim,
        execution_identity_certified=bool(rc.execution_identity_certified),
        execution_identity_basis=rc.execution_identity_basis,
        numerically_unresolved_components=tuple(rc.numerically_unresolved_components),
        caveats=tuple(traj.caveats), source_domain=rc.source_domain,
        standard_state_basis=rc.standard_state_basis, standard_state_verdict=rc.standard_state_verdict)


def build_phase_world(spec: SimulationSpec, phase: BoundaryPhase):
    """The CoupledWorld for one phase (exposed so a consumer can inspect the declared topology)."""
    b = _builder(spec.model.world)
    return b.phase_world(spec.model.params, b.species_namespace(), phase)


def run(spec: SimulationSpec) -> SimulationResult:
    """Integrate the schedule through the ONE generic integrator, stitching each phase's final state into the next
    (bounded roundoff clamps recorded as StitchEvents; a real positivity excursion is refused)."""
    if type(spec) is not SimulationSpec:
        raise SimulationSpecError("run() takes a SimulationSpec")
    b = _builder(spec.model.world)
    cat = _species_catalog(spec.model.world)
    sp = b.species_namespace()
    # the build path mints equal-valued Species each call; key on ONE canonical catalog (frozen, value-equal objects)
    by_name = b.species_catalog() if sp is None else {s.name: s for s in sp.__dict__.values()}
    state = {c: {by_name[s.name]: v for s, v in inv.items()} for c, inv in _initial_state_dict(spec, cat).items()}
    params = spec.model.params
    vols = b.volumes(params)

    frames, receipts, events = [], [], []
    structural = None
    t0 = 0.0
    for k, ph in enumerate(spec.schedule.phases):
        world = b.phase_world(params, sp, ph)
        if structural is None:
            structural = structural_conservation_check(world)
        traj = world.integrate(state, duration=float(ph.duration_s), n_steps=int(ph.n_steps),
                               scheme=spec.solver.scheme, rtol=spec.solver.rtol, atol=spec.solver.atol,
                               n_samples=spec.solver.n_samples)
        for j, t in enumerate(traj.times):
            amounts = {(c, s.name): float(traj.amounts[c][j][s]) for c in traj.compartments for s in traj.amounts[c][j]}
            derived = {c: _freeze_map({kk: vv for kk, vv in traj.equilibrium_derived[c][j].items()
                                       if isinstance(vv, (str, int, float, bool, type(None)))})
                       for c in traj.compartments}
            frames.append(Frame(API_VERSION, len(frames), float(t0 + t), ph.name, k, float(t),
                                MappingProxyType(amounts), MappingProxyType(derived)))
        receipts.append(_phase_receipt(ph.name, traj))
        last = {c: traj.amounts[c][-1] for c in traj.compartments}
        state, _ct, _cm, violations, adj = _restitch(last, vols)       # reused verbatim (XX-4)
        if violations:
            w = min(violations, key=lambda v: v[2])
            raise SimulationSpecError(f"phase {ph.name!r} ended with a REAL positivity excursion "
                                      f"({w[0]}/{w[1]} = {w[2]:.3e} mol > budget {w[3]:.3e}); refused, not clipped")
        for ev in adj:
            events.append(StitchEvent(ph.name, float(t0 + ph.duration_s), ev["compartment"], ev["species"],
                                      float(ev["added_mol"]), float(ev["budget"]),
                                      _freeze_map(dict(ev["element_impact"])), float(ev["charge_impact"])))
        t0 += float(ph.duration_s)

    stitched = MappingProxyType({(c, s.name): float(v) for c, inv in state.items() for s, v in inv.items()})
    ids = spec_identities(spec)
    return SimulationResult(
        api_version=API_VERSION, spec=spec, frames=tuple(frames), receipts=tuple(receipts),
        stitch_events=tuple(events), stitched_final=stitched,
        structural_conservation=_freeze_map(structural),
        admitted_tier=weakest(*[r.admitted_tier for r in receipts]) if receipts else ASSUMED_PARAMETER,
        identities=_freeze_map(ids))


# ============================================================ composition helpers
def continue_from(spec: SimulationSpec, result: SimulationResult, schedule: BoundarySchedule) -> SimulationSpec:
    """A new spec whose initial inventories are ``result``'s STITCHED final state (law a's right-hand side).  Phases
    come from the catalog, so the explicit per-species phase is re-derived, not guessed."""
    cat = _species_catalog(spec.model.world)
    initial = tuple(SpeciesInventory(c, s, cat[s].phase.value, float(v))
                    for (c, s), v in sorted(result.stitched_final.items()))
    return SimulationSpec(model=spec.model, initial=initial, schedule=schedule, solver=spec.solver)


def global_totals(frame: Frame, world: str = "unified_vinegar_bicarbonate") -> dict:
    """E.n over every compartment for one frame (element + charge totals) -- the same map the ledger uses."""
    cat = _species_catalog(world)
    state = {}
    for (c, s), v in frame.amounts.items():
        state.setdefault(c, {})[cat[s]] = v
    return _builder(world).component_totals(state)


# ============================================================ wire
def _plain(obj):
    if isinstance(obj, MappingProxyType) or isinstance(obj, dict):
        return {(("/".join(k)) if isinstance(k, tuple) else str(k)): _plain(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [_plain(v) for v in obj]
    if isinstance(obj, float) and not math.isfinite(obj):
        return None
    return obj


def frame_to_dict(f: Frame) -> dict:
    return {"api_version": f.api_version, "index": f.index, "time_s": f.time_s, "phase": f.phase,
            "phase_index": f.phase_index, "phase_time_s": f.phase_time_s,
            "amounts_mol": _plain(f.amounts), "derived": _plain(f.derived)}


def receipt_to_dict(r: PhaseReceipt) -> dict:
    fields = {k: _plain(getattr(r, k)) for k in r.__dataclass_fields__}
    if r.standard_state_verdict is None:
        # Preserve the existing wire projection for worlds outside the basis audit.
        for key in ("standard_state_basis", "standard_state_verdict", "source_domain"):
            del fields[key]
    else:
        fields["standard_state_verdict"] = r.standard_state_verdict.value
    return fields


def result_to_dict(res: SimulationResult) -> dict:
    """Strict-JSON wire form (allow_nan=False safe).  Stamped with API_VERSION at the top and on every frame."""
    return {
        "api_version": res.api_version,
        "stability": "RESEARCH-ONLY candidate; not stable, not in the wheel, not covered by COMPATIBILITY.md",
        "layers": dict(res.layers),
        "provenance": [e.__dict__ for e in res.spec.provenance.entries],
        "frames": [frame_to_dict(f) for f in res.frames],
        "receipts": [receipt_to_dict(r) for r in res.receipts],
        "stitch_events": [_plain(e.__dict__) for e in res.stitch_events],
        "stitched_final": _plain(res.stitched_final),
        "structural_conservation": _plain(res.structural_conservation),
        "admitted_tier": res.admitted_tier,
        "identities": _plain(res.identities),
        "validation_ladder": _plain(res.validation_ladder),
    }
