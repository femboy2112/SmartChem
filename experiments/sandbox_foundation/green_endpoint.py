"""Source-only, endpoint-only state-error control for small neutral affine worlds.

The reference works over the *exact values* of the model's binary64 inputs.
The enclosure covers the declared unsplit linear ODE. It says nothing about
empirical validity, uncertainty in those inputs, or between-sample errors.
"""

import json
import math
from dataclasses import dataclass, fields, is_dataclass
from fractions import Fraction as F
from hashlib import sha256

from .general_coupled import CoupledWorld
from .general_kernel import MassActionReversible
from .green_coupled import (
    CoupledLedger,
    LedgerContract,
    _coordinates,
    _record_with_receipt,
    _source,
    local_residual,
    verify_coupled_ledger,
)
from .green_residual import green_certificate, verify_green


def _number(value):
    """Bound input size and exclude implicit text/boolean and lossy integer conversions."""
    if (type(value) not in (int, float) or abs(value) > 2**53 or not math.isfinite(value)
            or (value != 0 and abs(value) < 2**-120)):
        raise ValueError("expected zero or a finite binary64 input of magnitude 2^-120 through 2^53")
    return F(value)


@dataclass(frozen=True)
class EndpointContract:
    duration_s: float
    scheme: str
    atol_mol: float
    rtol: float
    max_steps: int
    max_terms: int = 64

    def __post_init__(self):
        if _number(self.duration_s) <= 0 or _number(self.atol_mol) <= 0 or not 0 <= _number(self.rtol) < 1:
            raise ValueError("positive duration and absolute tolerance and 0 <= rtol < 1 required")
        if type(self.scheme) is not str or self.scheme not in ("lie", "strang", "monolithic"):
            raise ValueError("unsupported integration scheme")
        if type(self.max_steps) is not int or self.max_steps not in (1, 2, 4, 8, 16, 32):
            raise ValueError("max_steps must be a power of two from 1 through 32")
        if type(self.max_terms) is not int or not 1 <= self.max_terms <= 64:
            raise ValueError("reference budget must be 1 through 64")

    def ledger_contract(self, steps):
        # Independent per-subflow replay tolerance from the Principia comparison.
        return LedgerContract(float(self.duration_s), steps, self.scheme, 2e-10)


@dataclass(frozen=True)
class Enclosure:
    center_mol: tuple[F, ...]
    radius_mol: F
    degree: int


@dataclass(frozen=True)
class Attempt:
    steps: int
    ledger: CoupledLedger
    component_resolution: tuple[tuple[str, str], ...]
    max_local_mol: F
    max_harmonic_mol: F
    max_green_mol2: F
    max_ratio_upper: F


@dataclass(frozen=True)
class EndpointResult:
    source_sha256: str
    status: str
    enclosure: Enclosure | None
    trials: tuple[Attempt, ...]

    @property
    def endpoint_mol(self):
        return self.trials[-1].ledger.subflows[-1].after_mol if self.status == "WITHIN_TOLERANCE" else None


def _operator(world):
    """Independently assemble y' = G y in moles, with y[-1] = 1 for the affine term."""
    n = world.n_slots
    if n > 16 or any(sp.charge for _, sp in world._slots):
        raise ValueError("the exact endpoint reference supports at most 16 neutral slots")
    # The kernel checked each system's labels. A separate mutable cache
    # in the coupled world must also cover every declared component.
    elements = {e for _, sp in world._slots for e in sp.elements}
    if world.component_labels != (*sorted(elements), "charge"):
        raise ValueError("world component basis disagrees with the declared species")
    idx = {key: i for i, key in enumerate(world._slots)}
    g = [[F(0)] * (n + 1) for _ in range(n + 1)]
    volume = {c.name: _number(c.system.volume_L) for c in world.compartments}
    for comp in world.compartments:
        for rx in comp.system.reactions:
            law = rx.rate_law
            directions = ((law.kf, rx.reactants, 1), (law.kr, rx.products, -1)) if (
                type(law) is MassActionReversible
            ) else ((law.k, rx.reactants, 1),)
            for rate, side, sign in directions:
                if not rate:
                    continue
                if len(side) != 1 or side[0][1] != 1:
                    raise ValueError("expected first order direction")
                col = idx[comp.name, side[0][0]]
                for sp, coefficient in rx.stoich:
                    g[idx[comp.name, sp]][col] += sign * coefficient * _number(rate)
    for face in world.interfaces:
        a, b = idx[face.a, face.species_a], idx[face.b, face.species_b]
        k = _number(face.k_transfer)
        for tail, head, rate in ((a, b, k / volume[face.a]),
                                 (b, a, k * _number(face.partition) / volume[face.b])):
            g[tail][tail] -= rate
            g[head][tail] += rate
    for port in world.boundaries:
        j = idx[port.compartment, port.species]
        if port.mode == "feed":
            if port.rate < 0:
                raise ValueError("negative constant feed can cross zero, use a zero-reservoir drain")
            g[j][-1] += _number(port.rate)
        else:
            k = _number(port.k_transfer)
            g[j][j] -= k / volume[port.compartment]
            g[j][-1] += k * _number(port.target_conc)
    return g


def _enclose(operator, start, contract):
    """Taylor action with a geometric tail majorant in the augmented infinity norm."""
    matrix = [[x * F(contract.duration_s) for x in row] for row in operator]
    norm = max(sum(map(abs, row)) for row in matrix)
    term = total = tuple(F(float(x)) for x in start) + (F(1),)
    sparse = [[(i, a) for i, a in enumerate(row) if a] for row in matrix]
    for degree in range(contract.max_terms):
        term = tuple(sum((a * term[i] for i, a in row), F(0)) / (degree + 1) for row in sparse)
        # term is now the first omitted vector. The norm ratio cannot
        # exceed ||T G||_inf/(degree+2) for any subsequent term.
        ratio = norm / (degree + 2)
        if not any(term):
            return Enclosure(total[:-1], F(0), degree)
        if ratio < 1:
            radius = max(map(abs, term)) / (1 - ratio)
            if radius <= F(contract.atol_mol) / 8:
                return Enclosure(total[:-1], radius, degree)
        total = tuple(x + dx for x, dx in zip(total, term))
    return None


def _attempt(world, initial, contract, box, steps):
    request = contract.ledger_contract(steps)
    ledger, receipt = _record_with_receipt(world, initial, request)
    if not (receipt.execution_identity_certified and receipt.material_balance_closed
            and receipt.positivity_held and verify_coupled_ledger(world, initial, request, ledger)):
        raise ValueError("unresolved numerical balance, execution identity, positivity or signed replay")
    local = harmonic = stress = F(0)
    for row in ledger.subflows:
        graph, delta = local_residual(world, row)
        check = green_certificate(graph, delta)
        if not verify_green(graph, delta, check):
            raise ValueError("Green certificate failed verification")
        local = max(local, max(map(abs, delta)))
        harmonic = max(harmonic, max(map(abs, check.harmonic)))
        stress = max(stress, check.squared_norm_mol2)
    if local > F("1e-12"):
        raise ValueError("local channel imbalance exceeds the 1e-12 mol per-slot audit budget")
    # Upper-bound the numerator and lower-bound the denominator for every
    # exact state in the box. The denominator is always strictly positive.
    radius = box.radius_mol
    ratios = (
        (abs(F(x) - center) + radius)
        / (F(contract.atol_mol) + F(contract.rtol) * max(F(0), abs(center) - radius))
        for x, center in zip(ledger.subflows[-1].after_mol, box.center_mol)
    )
    return Attempt(steps, ledger, tuple(sorted(receipt.component_resolution.items())),
                   local, harmonic, stress, max(ratios))


def resolve_endpoint(world: CoupledWorld, initial: dict, contract: EndpointContract) -> EndpointResult:
    """Return the first resolved endpoint, or a budget disposition with no accepted state."""
    if type(contract) is not EndpointContract:
        raise ValueError("expected an EndpointContract")
    _coordinates(world)  # exact model type, certificate, slot ordering, supported chemistry
    for entries in initial.values():
        for value in entries.values():
            _number(value)
    start = world._pack(initial)
    source = (_source(world, start, contract.ledger_contract(1)), "vitriol-affine-endpoint-v1",
              float(contract.atol_mol).hex(), float(contract.rtol).hex(), contract.max_steps, contract.max_terms)
    key = sha256(json.dumps(source, separators=(",", ":")).encode()).hexdigest()
    box = _enclose(_operator(world), start, contract)
    if box is None:
        return EndpointResult(key, "INCOMPLETE_REFERENCE", None, ())
    trials = []
    steps = 1
    while steps <= contract.max_steps:
        trial = _attempt(world, initial, contract, box, steps)
        trials.append(trial)
        if trial.max_ratio_upper <= 1:
            return EndpointResult(key, "WITHIN_TOLERANCE", box, tuple(trials))
        steps *= 2
    return EndpointResult(key, "INCOMPLETE_STEPS", box, tuple(trials))


def _identical(expected, actual):
    """Same-build in-process replay. Do not equate a bool with 1 or +0.0 with -0.0."""
    if type(expected) is not type(actual):
        return False
    if is_dataclass(expected):
        return all(_identical(getattr(expected, f.name), getattr(actual, f.name)) for f in fields(expected))
    if type(expected) is tuple:
        return len(actual) == len(expected) and all(_identical(a, b) for a, b in zip(expected, actual))
    if type(expected) is float:
        return expected.hex() == actual.hex()
    return expected == actual


def verify_endpoint(world, initial, contract, result):
    """Regenerate even unsuccessful attempts and their signed histories under the caller's expected inputs."""
    return _identical(resolve_endpoint(world, initial, contract), result)
