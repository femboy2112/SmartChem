"""Opt-in research ledger for the sandbox's bounded first-order coupled worlds."""

import hashlib
import json
import math
from dataclasses import dataclass
from fractions import Fraction as F

import numpy as np
from scipy.integrate import solve_ivp
from scipy.linalg import expm

from .general_coupled import CoupledWorld
from .general_kernel import MassActionIrreversible, MassActionReversible
from .green_residual import Incidence


@dataclass(frozen=True)
class LedgerContract:
    duration_s: float
    steps: int
    scheme: str
    acceptance_mol: float
    rtol: float = 1e-10
    atol: float = 1e-14

    def __post_init__(self):
        if type(self.steps) is not int or not 1 <= self.steps <= 32:
            raise ValueError("coupled ledger requires 1..32 macrosteps")
        if self.scheme not in ("monolithic", "lie", "strang"):
            raise ValueError("unknown coupled ledger splitting scheme")
        values = (self.duration_s, self.acceptance_mol, self.rtol, self.atol)
        if any(type(x) not in (int, float) or not math.isfinite(x) or x <= 0 for x in values):
            raise ValueError("ledger duration and tolerances must be finite and positive")
        if self.duration_s / (2 * self.steps) == 0:
            raise ValueError("substep duration is below floating resolution")


@dataclass(frozen=True)
class SubflowLedger:
    operator: str
    duration_s: float
    before_mol: tuple[float, ...]
    after_mol: tuple[float, ...]
    reaction_mol: tuple[float, ...]
    transfer_mol: tuple[float, ...]
    boundary_mol: tuple[float, ...]


@dataclass(frozen=True)
class CoupledLedger:
    source_sha256: str
    unit: str
    subflows: tuple[SubflowLedger, ...]


@dataclass(frozen=True)
class _Coordinates:
    graph: Incidence
    reactions: tuple
    interfaces: tuple
    boundaries: tuple


def _coordinates(world) -> _Coordinates:
    if type(world) is not CoupledWorld:
        raise ValueError("the ledger requires the sandbox's concrete CoupledWorld")
    world._verify_world_certificate()
    slots = [(c.name, sp) for c in world.compartments for sp in c.system.species]
    if (world.n_slots != len(slots) or world._slots != slots
            or world._slot != {key: i for i, key in enumerate(slots)}
            or world._comp != {c.name: c for c in world.compartments}):
        raise ValueError("coupled ledger slot map disagrees with the source declaration")
    if world._has_equilibrium or any(c.equilibrium is not None for c in world.compartments) or world.bulk_exchanges:
        raise ValueError("the coupled ledger requires no equilibrium projection or bulk exchange")
    nz = world.n_slots
    reactions = []
    for comp in world.compartments:
        for reaction in comp.system.reactions:
            law = reaction.rate_law
            if type(law) not in (MassActionIrreversible, MassActionReversible):
                raise ValueError("the coupled ledger requires audited first-order mass action")
            fwd, back = (law.k, 0) if type(law) is MassActionIrreversible else (law.kf, law.kr)
            for rate, side in ((fwd, reaction.reactants), (back, reaction.products)):
                if rate and (len(side) != 1 or side[0][1] != 1):
                    raise ValueError("each active reaction direction must be first order")
            slots = tuple((world._slot[(comp.name, sp)], coeff) for sp, coeff in reaction.stoich)
            reactions.append((comp, reaction, slots))
    interfaces = tuple((world._slot[(x.a, x.species_a)], world._slot[(x.b, x.species_b)], x)
                       for x in world.interfaces if x.k_transfer)
    if len(reactions) > 128 or len(world.boundaries) > 128:
        raise ValueError("coupled ledger channel budget exceeded")
    graph = Incidence(nz, tuple((a, b) for a, b, _ in interfaces))
    boundaries = tuple((world._slot[(x.compartment, x.species)], x) for x in world.boundaries)
    return _Coordinates(graph, tuple(reactions), interfaces, boundaries)


def _source(world, initial, contract):
    values = [float(x).hex() for x in (contract.duration_s, contract.acceptance_mol, contract.rtol, contract.atol)]
    payload = ("principia-coupled-ledger-v1", world._world_certificate, "mol", "s",
               [float(x).hex() for x in initial], contract.steps, contract.scheme, values)
    return hashlib.sha256(json.dumps(payload, separators=(",", ":")).encode()).hexdigest()


def _float_tuple(a):
    return tuple(float(x) for x in a)


class _RecordingWorld(CoupledWorld):
    """Use the inherited macro-step scheduler and inventory RHS with added ODE channels."""

    def __init__(self, world, coordinates):
        super().__init__(world.compartments, world.interfaces, world.boundaries, temperature_K=world.temperature_K)
        self.coordinates = coordinates
        self.subflows = []
        self.rhs_calls = 0

    def _flow(self, y, acc, which, dt, rtol, atol):
        nr, ni, nb = map(len, (self.coordinates.reactions, self.coordinates.interfaces, self.coordinates.boundaries))
        n = len(y)

        def derivative(_t, z):
            self.rhs_calls += 1
            if self.rhs_calls > 200_000:
                raise ValueError("coupled ledger RHS budget exhausted")
            amounts = z[:n]
            d_inventory = np.zeros(n)
            d_reaction = np.zeros(nr)
            d_transfer = np.zeros(ni)
            d_boundary = np.zeros(nb)
            if which in ("reaction", "both"):
                d_inventory += self._reaction_rhs(amounts)
                for k, (comp, reaction, slots) in enumerate(self.coordinates.reactions):
                    volume = comp.system.volume_L
                    concentrations = {sp: amounts[index] / volume
                                      for (sp, _), (index, _) in zip(reaction.stoich, slots)}
                    d_reaction[k] = volume * reaction.rate_law.evaluate(reaction, concentrations)
            if which in ("transport", "both"):
                d_transport, d_boundary = self._transport_rhs_and_flux(amounts)
                d_inventory += d_transport
                for k, (a, b, iface) in enumerate(self.coordinates.interfaces):
                    ca = amounts[a] / self._comp[iface.a].system.volume_L
                    cb = amounts[b] / self._comp[iface.b].system.volume_L
                    d_transfer[k] = iface.k_transfer * (ca - iface.partition * cb)
            return np.concatenate((d_inventory, d_reaction, d_transfer, d_boundary))

        start = np.concatenate((y, np.zeros(nr + ni + nb)))
        solution = solve_ivp(derivative, (0, dt), start, method="BDF", rtol=rtol, atol=atol, t_eval=[dt])
        if not solution.success:
            raise ValueError(f"coupled ledger solve failed for {which}: {solution.message}")
        end = solution.y[:, -1]
        if not np.isfinite(end).all() or (end[:n] < 0).any():
            raise ValueError("nonfinite channel or negative inventory in a recorded subflow")
        boundary = end[n + nr + ni:]
        self.subflows.append(SubflowLedger(which, dt, _float_tuple(y), _float_tuple(end[:n]),
                                           _float_tuple(end[n:n + nr]), _float_tuple(end[n + nr:n + nr + ni]),
                                           _float_tuple(boundary)))
        return end[:n], acc + boundary


def _affine_reference(world, c):
    """Assemble channel and inventory maps from declarations without calling the ODE RHS."""
    n = world.n_slots
    reaction = np.zeros((len(c.reactions), n + 1))
    transfer = np.zeros((len(c.interfaces), n + 1))
    boundary = np.zeros((len(c.boundaries), n + 1))
    r_inventory, t_inventory = np.zeros((n, n + 1)), np.zeros((n, n + 1))
    for k, (comp, rx, slots) in enumerate(c.reactions):
        law = rx.rate_law
        forward, reverse = (law.k, 0) if type(law) is MassActionIrreversible else (law.kf, law.kr)
        for index, coefficient in slots:
            if coefficient == -1:
                reaction[k, index] = forward
            elif coefficient == 1:
                reaction[k, index] = -reverse
        for index, coefficient in slots:
            r_inventory[index] += coefficient * reaction[k]
    for k, (a, b, iface) in enumerate(c.interfaces):
        transfer[k, a] = iface.k_transfer / world._comp[iface.a].system.volume_L
        transfer[k, b] = -(iface.k_transfer * iface.partition) / world._comp[iface.b].system.volume_L
        t_inventory[a] -= transfer[k]
        t_inventory[b] += transfer[k]
    for k, (index, port) in enumerate(c.boundaries):
        if port.mode == "feed":
            boundary[k, -1] = port.rate
        else:
            boundary[k, index] = -port.k_transfer / world._comp[port.compartment].system.volume_L
            boundary[k, -1] = port.k_transfer * port.target_conc
        t_inventory[index] += boundary[k]
    return reaction, transfer, boundary, r_inventory, t_inventory


def _check_budget(reference, start, contract):
    if any(not np.all(np.isfinite(row)) or np.max(np.abs(row), initial=0.0) > 128 / contract.duration_s
           for row in reference):
        raise ValueError("affine Green control exceeds the duration/rate budget")
    if np.max(start) > 1e100:
        raise ValueError("affine Green control exceeds the inventory budget")


def record_coupled_ledger(world: CoupledWorld, initial: dict, contract: LedgerContract) -> CoupledLedger:
    """Capture the inventory and actual integrated, oriented molar channels from a bounded solve."""
    return _record_with_receipt(world, initial, contract)[0]


def _record_with_receipt(world, initial, contract):
    c = _coordinates(world)
    start = world._pack(initial)
    _check_budget(_affine_reference(world, c), start, contract)
    recording_world = _RecordingWorld(world, c)
    source = _source(world, start, contract)
    trajectory = recording_world.integrate(
        recording_world._unpack(start), duration=contract.duration_s, n_steps=contract.steps,
        scheme=contract.scheme, rtol=contract.rtol, atol=contract.atol, require_certified_execution=True,
    )
    world._verify_world_certificate()
    return CoupledLedger(source, "mol", tuple(recording_world.subflows)), trajectory.receipt


def _reference_flow(operator, duration, start, reference):
    reaction, transfer, boundary, r_inventory, t_inventory = reference
    n = len(start)
    react = operator in ("both", "reaction")
    carry = operator in ("both", "transport")
    inventory = (r_inventory * react) + (t_inventory * carry)
    # Integrate the linear affine state and the time integral of that state via a block exponential.
    # The latter supplies all channel totals with a single integral per inventory coordinate.
    a = np.zeros((2 * (n + 1), 2 * (n + 1)))
    a[:n, :n + 1] = inventory
    a[n + 1:, :n + 1] = np.eye(n + 1)
    state = np.zeros(2 * (n + 1))
    state[:n] = start
    state[n] = 1
    end = expm(a * duration) @ state
    integral = end[n + 1:]
    return end[:n], (reaction * react) @ integral, (transfer * carry) @ integral, (boundary * carry) @ integral


def _expected_subflows(contract):
    dt = contract.duration_s / contract.steps
    if contract.scheme == "monolithic":
        block = (("both", dt),)
    elif contract.scheme == "lie":
        block = (("reaction", dt), ("transport", dt))
    else:
        block = (("reaction", dt / 2), ("transport", dt), ("reaction", dt / 2))
    return block * contract.steps


def verify_coupled_ledger(world: CoupledWorld, initial: dict, contract: LedgerContract,
                          ledger: CoupledLedger) -> bool:
    """Replay an external expected source and verify endpoints and each channel within acceptance_mol."""
    c = _coordinates(world)
    start = world._pack(initial)
    if (type(ledger) is not CoupledLedger or type(ledger.source_sha256) is not str
            or ledger.source_sha256 != _source(world, start, contract)
            or type(ledger.unit) is not str or ledger.unit != "mol"):
        return False
    expected = _expected_subflows(contract)
    if type(ledger.subflows) is not tuple or len(expected) != len(ledger.subflows):
        return False
    reference = _affine_reference(world, c)
    _check_budget(reference, start, contract)
    before = _float_tuple(start)
    for (operator, duration), record in zip(expected, ledger.subflows):
        if (type(record) is not SubflowLedger or type(record.operator) is not str or record.operator != operator
                or type(record.duration_s) is not float or record.duration_s != duration
                or type(record.before_mol) is not tuple or record.before_mol != before
                or any(type(x) is not float for x in record.before_mol)):
            return False
        check = _reference_flow(operator, duration, before, reference)
        for observed, predicted in zip((record.after_mol, record.reaction_mol,
                                        record.transfer_mol, record.boundary_mol), check):
            if (type(observed) is not tuple or len(observed) != len(predicted)
                    or any(type(x) is not float or not math.isfinite(x) for x in observed)
                    or not np.all(np.abs(np.asarray(observed) - predicted) <= contract.acceptance_mol)):
                return False
        if any(x < 0 for x in record.after_mol):
            return False
        before = record.after_mol
    return True


def local_residual(world: CoupledWorld, subflow: SubflowLedger) -> tuple[Incidence, tuple[F, ...]]:
    """Evaluate delta n - N xi - B j - q exactly on the recorded binary64 values."""
    c = _coordinates(world)
    before, after = subflow.before_mol, subflow.after_mol
    if (len(before), len(after), len(subflow.reaction_mol), len(subflow.transfer_mol), len(subflow.boundary_mol)) != (
            world.n_slots, world.n_slots, len(c.reactions), len(c.interfaces), len(c.boundaries)):
        raise ValueError("local residual channel dimension mismatch")
    residual = [F(a) - F(b) for a, b in zip(after, before)]
    for (_, _, slots), extent in zip(c.reactions, subflow.reaction_mol):
        for index, coefficient in slots:
            residual[index] -= coefficient * F(extent)
    for i, flow in enumerate(c.graph.divergence(tuple(F(x) for x in subflow.transfer_mol))):
        residual[i] -= flow
    for (index, _), boundary in zip(c.boundaries, subflow.boundary_mol):
        residual[index] -= F(boundary)
    return c.graph, tuple(residual)


def component_residuals(world: CoupledWorld, residual_mol: tuple[F, ...]) -> dict:
    """Return exact global element and net charge residuals in mol of the declared component."""
    if len(residual_mol) != world.n_slots:
        raise ValueError("component residual dimension mismatch")
    return {label: sum((F(value) * (sp.charge if label == "charge" else sp.count(label))
                        for (_, sp), value in zip(world._slots, residual_mol)), F(0))
            for label in world.component_labels}
