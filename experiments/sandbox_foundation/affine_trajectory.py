"""Sampled trajectories of switched, neutral affine models, for source-tree research.

See docs/research/vitriol/trajectory for the norm, coverage proof and exclusions.
No claim about unsampled times, true parameter uncertainty or empirical accuracy.
"""

import json
from dataclasses import dataclass
from fractions import Fraction as F
from hashlib import sha256
from math import ceil
from pathlib import Path

from .general_coupled import CoupledWorld
from .green_coupled import _affine_reference, _check_budget, _coordinates
from .green_endpoint import (
    Attempt,
    EndpointContract,
    _attempt,
    _enclose,
    _identical,
    _number,
    _operator,
)


@dataclass(frozen=True)
class Stage:
    """Successive positive observation gaps with a fixed model and no state jump.

    Optional representation-error bounds are the induced atom-weighted 1-norm
    of the error in A and the matching vector norm of the error in b, y'=Ay+b.
    Defaults make the claim only for the exact represented coefficients.
    """

    world: CoupledWorld
    intervals_s: tuple[float, ...]
    operator_error_per_s: float = 0.0
    source_error_atom_mol_per_s: float = 0.0

    def __post_init__(self):
        if type(self.world) is not CoupledWorld:
            raise ValueError("expected a concrete CoupledWorld")
        if (type(self.intervals_s) is not tuple or not 1 <= len(self.intervals_s) <= 16
                or any(_number(dt) <= 0 for dt in self.intervals_s)):
            raise ValueError("expected a tuple of 1..16 positive observation gaps")
        if _number(self.operator_error_per_s) < 0 or _number(self.source_error_atom_mol_per_s) < 0:
            raise ValueError("representation radii must be nonnegative")
        if any(F(dt) * F(self.operator_error_per_s) >= 1 for dt in self.intervals_s):
            raise ValueError("perturbation bound requires gap times operator error below one")


@dataclass(frozen=True)
class TrajectoryContract:
    atol_mol: float
    rtol: float
    scheme: str = "strang"
    max_steps: int = 32
    max_terms: int = 64
    max_subdivisions: int = 16

    def __post_init__(self):
        self.endpoint(1.0)
        if type(self.max_subdivisions) is not int or self.max_subdivisions not in (1, 2, 4, 8, 16):
            raise ValueError("max_subdivisions must be a power of two from 1 through 16")

    def endpoint(self, duration_s):
        return EndpointContract(duration_s, self.scheme, self.atol_mol, self.rtol, self.max_steps, self.max_terms)


@dataclass(frozen=True)
class Reference:
    """A uniform per-slot box plus its separate weighted contributions."""

    center_mol: tuple[F, ...]
    radius_mol: F
    numerical_atom_mol: F
    initial_atom_mol: F
    parameter_atom_mol: F
    degrees: tuple[int, ...]


@dataclass(frozen=True)
class Frame:
    stage_sha256: str
    time_s: F
    side: str
    amounts_mol: tuple[float, ...]
    reference: Reference
    max_ratio_upper: F


@dataclass(frozen=True)
class Trial:
    steps: int
    frames: tuple[Frame, ...]
    gaps: tuple[Attempt, ...]
    max_ratio_upper: F


@dataclass(frozen=True)
class Trajectory:
    source_sha256: str
    stage_sha256: tuple[str, ...]
    status: str
    trials: tuple[Trial, ...]

    @property
    def frames(self):
        return self.trials[-1].frames if self.status == "WITHIN_TOLERANCE" else None


def _digest(data):
    return sha256(json.dumps(data, separators=(",", ":")).encode()).hexdigest()


def _build():
    names = ("affine_trajectory", "green_endpoint", "green_coupled", "green_residual", "general_coupled",
             "general_kernel", "general_equilibrium", "claim_tiers", "admissibility")
    return _digest([(name, sha256(Path(__file__).with_name(name + ".py").read_bytes()).hexdigest())
                    for name in names])


_BUILD = _build()


def _pins(stages, initial, radii, contract):
    if _build() != _BUILD:
        raise ValueError("source files changed after import")
    pins = []
    for index, stage in enumerate(stages):
        stage.world._verify_world_certificate()
        # Evidence labels and whether an effective law is declared elementary
        # are deliberately outside the kernel's execution identity.
        labels = [sp.data_status for _, sp in stage.world._slots]
        flags = [r.elementary for c in stage.world.compartments for r in c.system.reactions]
        if any(type(flag) is not bool for flag in flags):
            raise ValueError("elementary must be a boolean declaration")
        pins.append(_digest(("vitriol-affine-stage-v1", _BUILD, index, stage.world._world_certificate, labels, flags,
                             [float(t).hex() for t in stage.intervals_s], float(stage.operator_error_per_s).hex(),
                             float(stage.source_error_atom_mol_per_s).hex())))
    numbers = [float(v).hex() for v in (*initial, *radii, contract.atol_mol, contract.rtol)]
    return (_digest(("vitriol-affine-trajectory-v1", pins, numbers, contract.scheme, contract.max_steps,
                     contract.max_terms, contract.max_subdivisions)), tuple(pins))


def _pack(world, mapping):
    if type(mapping) is not dict or any(type(row) is not dict for row in mapping.values()):
        raise ValueError("expected compartment to species to amount mappings")
    for row in mapping.values():
        for amount in row.values():
            _number(amount)
    return tuple(map(float, world._pack(mapping)))


def _check_contraction(matrix, weights):
    """Prove L=1 is an upper bound for differences in this fixed weighted norm."""
    n = len(weights)
    if len(matrix) != n + 1 or any(len(row) != n + 1 for row in matrix):
        raise ValueError("generator dimension mismatch")
    if not n or min(weights) <= 0 or any(matrix[-1]):
        raise ValueError("positive weights and constant augmented coordinate required")
    for i, row in enumerate(matrix[:-1]):
        if any(entry < 0 for j, entry in enumerate(row) if i != j):
            raise ValueError("negative off-diagonal or source in affine generator")
    for j in range(n):
        if sum(w * row[j] for w, row in zip(weights, matrix[:-1])) > 0:
            raise ValueError("generator can amplify the weighted inventory norm")


def _basis(world):
    return (world._slots, _number(world.temperature_K),
            tuple((c.name, _number(c.system.volume_L)) for c in world.compartments))


def _prepare(stages, initial, radii, contract):
    if type(contract) is not TrajectoryContract:
        raise ValueError("expected a TrajectoryContract")
    contract.__post_init__()
    if type(stages) is not tuple or not 1 <= len(stages) <= 16 or any(type(s) is not Stage for s in stages):
        raise ValueError("expected a tuple of 1..16 stages")
    for stage in stages:
        stage.__post_init__()
        if not 1 <= stage.world.n_slots <= 16:
            raise ValueError("the trajectory requires 1..16 neutral slots")
        stage.world._verify_world_certificate()
    if sum(len(s.intervals_s) for s in stages) > 16:
        raise ValueError("at most 16 gaps in total")
    first = stages[0].world
    initial = _pack(first, initial)
    radii = _pack(first, {} if radii is None else radii)
    if any(r > n for r, n in zip(radii, initial)):
        raise ValueError("initial representation interval crosses zero")
    weights = tuple(sum(count for _, count in sp.composition) for _, sp in first._slots)
    matrices = []
    for stage in stages:
        world = stage.world
        coordinates = _coordinates(world)
        if _basis(world) != _basis(first):
            raise ValueError("switch requires a fixed slot, volume and temperature basis")
        matrix = _operator(world)
        _check_contraction(matrix, weights)
        _check_budget(_affine_reference(world, coordinates), initial,
                      contract.endpoint(max(stage.intervals_s)).ledger_contract(1))
        matrices.append(matrix)
    return initial, radii, weights, matrices


def _norm(vector, weights):
    return sum((w * abs(F(x)) for w, x in zip(weights, vector, strict=True)), F(0))


def _up(value):
    """Round nonnegative bounds up to multiples of 2^-256 to limit denominator growth."""
    q = 1 << 256
    return F(ceil(value * q), q)


@dataclass(frozen=True)
class _TaylorBudget:
    """Exact internal budgets for #188's Taylor action, including sub-binary64 tolerances."""

    duration_s: F
    atol_mol: F
    max_terms: int


def _advance(matrix, weights, prev, dt, contract, n_gaps, parameter):
    # A failed finer-resolution attempt must restart from the last certified
    # reference, never from the floating solver or a partial Taylor prefix.
    parts = 1
    while parts <= contract.max_subdivisions:
        center = prev.center_mol
        error = prev.numerical_atom_mol
        terms = []
        budget = _TaylorBudget(dt / parts, F(contract.atol_mol) / (sum(weights) * n_gaps * parts),
                               contract.max_terms)
        for _ in range(parts):
            box = _enclose(matrix, center, budget)
            if box is None:
                break
            # _enclose starts at binary64. Keep each center in exactly that
            # format and include every rounding displacement in the enclosure.
            center = tuple(F(float(x)) for x in box.center_mol)
            displacement = (c - x for c, x in zip(center, box.center_mol))
            error = _up(error + _norm(displacement, weights) + sum(weights) * box.radius_mol)
            terms.append(box.degree)
        else:
            radius = (error + prev.initial_atom_mol + parameter) / min(weights)
            return Reference(center, radius, error, prev.initial_atom_mol, parameter, tuple(terms))
        parts *= 2
    return None


def _references(stages, matrices, initial, radii, weights, contract):
    e0 = _norm(radii, weights)
    refs = [Reference(tuple(map(F, initial)), e0 / min(weights), F(0), e0, F(0), ())]
    mass = _norm(initial, weights) + e0
    parameter = F(0)
    n_gaps = sum(len(s.intervals_s) for s in stages)
    for stage, matrix in zip(stages, matrices):
        source = _norm((row[-1] for row in matrix[:-1]), weights)
        da, db = F(stage.operator_error_per_s), F(stage.source_error_atom_mol_per_s)
        for gap in stage.intervals_s:
            dt = F(gap)
            # Duhamel inequality for the perturbed path supremum M on this
            # gap gives M <= mass + dt*(source + db + da*M).
            mass = _up((mass + dt * (source + db)) / (1 - dt * da))
            parameter = _up(parameter + dt * (da * mass + db))
            ref = _advance(matrix, weights, refs[-1], dt, contract, n_gaps, parameter)
            if ref is None:
                return None
            refs.append(ref)
    return refs


def _trial(stages, pins, initial, refs, contract, steps):
    t = F(0)
    y = initial
    ref = refs[0]
    # At time zero the computed state equals the declared center.
    ratio = max(ref.radius_mol / (F(contract.atol_mol) + F(contract.rtol) *
                                 max(F(0), abs(c) - ref.radius_mol)) for c in ref.center_mol)
    frames, gaps = [], []
    for stage, pin in zip(stages, pins):
        frames.append(Frame(pin, t, "start", y, ref, ratio))
        for index, dt in enumerate(stage.intervals_s, 1):
            t += F(dt)
            ref = refs[len(gaps) + 1]
            # This is a global unsplit reference, not a local solve from y.
            gap = _attempt(stage.world, stage.world._unpack(y), contract.endpoint(dt), ref, steps)
            gaps.append(gap)
            ratio = gap.max_ratio_upper
            y = gap.ledger.subflows[-1].after_mol
            side = "end" if index == len(stage.intervals_s) else "sample"
            frames.append(Frame(pin, t, side, y, ref, ratio))
    return Trial(steps, tuple(frames), tuple(gaps), max(f.max_ratio_upper for f in frames))


def resolve_trajectory(stages, initial, contract, *, initial_radii_mol=None) -> Trajectory:
    """Certify all requested samples together, or return no accepted history.

    The optional symmetric input radii use the same nested mapping as initial.
    Unsupported worlds, failed signed checks and invalid inputs raise ValueError.
    """
    start, radii, weights, matrices = _prepare(stages, initial, initial_radii_mol, contract)
    source, pins = _pins(stages, start, radii, contract)
    refs = _references(stages, matrices, start, radii, weights, contract)
    trials = []
    status = "INCOMPLETE_REFERENCE"
    if refs is not None:
        status = "INCOMPLETE_STEPS"
        steps = 1
        while steps <= contract.max_steps:
            trial = _trial(stages, pins, start, refs, contract, steps)
            trials.append(trial)
            if trial.max_ratio_upper <= 1:
                status = "WITHIN_TOLERANCE"
                break
            steps *= 2
    if (source, pins) != _pins(stages, start, radii, contract):
        raise ValueError("trajectory model changed during resolution")
    return Trajectory(source, pins, status, tuple(trials))


def verify_trajectory(stages, initial, contract, result, *, initial_radii_mol=None):
    """Same-build replay under caller-supplied declarations, including rejected trials."""
    expected = resolve_trajectory(stages, initial, contract, initial_radii_mol=initial_radii_mol)
    return _identical(expected, result)
