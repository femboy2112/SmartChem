"""Independent checks for the endpoint contract and its refusal boundaries."""

from dataclasses import replace
from decimal import Decimal, localcontext
from fractions import Fraction as F

import pytest

from experiments.sandbox_foundation import reactive_grid_xxv as rg
from experiments.sandbox_foundation.general_coupled import (
    Compartment,
    CoupledWorld,
    ExternalBoundary,
    InterfaceTransfer,
)
from experiments.sandbox_foundation.general_kernel import (
    ChemicalSystem,
    KernelError,
    MassActionIrreversible,
    Reaction,
    Species,
    StaleCertificateError,
)
from experiments.sandbox_foundation.green_coupled import (
    LedgerContract,
    record_coupled_ledger,
    verify_coupled_ledger,
)
from experiments.sandbox_foundation.principia_green_probe import _make_control

A = Species.of("A", {"X": 1})
A2 = Species.of("A2", {"X": 2})


def test_replay_does_not_hide_negative_inventory_below_channel_tolerance():
    world = CoupledWorld([Compartment("left", ChemicalSystem([A], []))])
    contract = LedgerContract(1.0, 1, "monolithic", 2e-10)
    ledger = record_coupled_ledger(world, {}, contract)
    assert verify_coupled_ledger(world, {}, contract, ledger)
    row, = ledger.subflows
    for mutant in (replace(row, after_mol=(-1e-12,)), replace(row, duration_s=True)):
        assert not verify_coupled_ledger(world, {}, contract, replace(ledger, subflows=(mutant,)))


def _resolve(world, initial, **changes):
    from experiments.sandbox_foundation.green_endpoint import (
        EndpointContract,
        resolve_endpoint,
    )

    contract = replace(EndpointContract(2.0, "strang", 1e-4, 5e-4, 16), **changes)
    return contract, resolve_endpoint(world, initial, contract)


def _six_cells():
    spec, raw = _make_control()
    return rg.build_reactive_world(spec, {"west"}), rg._initial_state(spec, raw)


def test_noncommuting_model_requires_refinement_even_when_balance_is_tight():
    world, initial = _six_cells()
    contract, result = _resolve(world, initial)
    assert result.status == "WITHIN_TOLERANCE"
    assert len(result.trials) > 1
    assert all(t.max_local_mol <= F("1e-12") for t in result.trials)
    assert all(t.max_ratio_upper > 1 for t in result.trials[:-1])
    assert result.trials[-1].max_ratio_upper <= 1
    assert result.endpoint_mol == result.trials[-1].ledger.subflows[-1].after_mol
    assert tuple(t.steps for t in result.trials) == tuple(2**i for i in range(len(result.trials)))
    assert result.trials[-1].steps <= contract.max_steps
    assert result.enclosure.radius_mol <= F(contract.atol_mol) / 8


def test_step_budget_is_incomplete_even_if_channel_replay_succeeds():
    world, initial = _six_cells()
    _, result = _resolve(world, initial, max_steps=2)
    assert result.status == "INCOMPLETE_STEPS" and result.endpoint_mol is None
    assert len(result.trials) == 2
    assert all(t.max_ratio_upper > 1 for t in result.trials)
    _, short = _resolve(world, initial, max_terms=1)
    assert short.status == "INCOMPLETE_REFERENCE"
    assert short.endpoint_mol is None and not short.trials and short.enclosure is None


def test_first_order_fragmentation_and_activity_boundary_agree_with_closed_form():
    # A2 -> 2 A, plus fixed-activity exchange of A2 only.
    rx = Reaction("split", ((A2, -1), (A, 2)), MassActionIrreversible(0.25))
    vessel = Compartment("v", ChemicalSystem([A2, A], [rx], volume_L=3.0))
    port = ExternalBoundary("port", "v", A2, "fixed_activity", k_transfer=0.75, target_conc=0.125)
    world = CoupledWorld([vessel], boundaries=[port])
    _, result = _resolve(world, {"v": {A2: 0.5}}, scheme="monolithic", atol_mol=1e-12, rtol=1e-8)
    assert result.status == "WITHIN_TOLERANCE"
    with localcontext() as ctx:
        ctx.prec = 60
        # n' = -n/2 + 3/32, n(0)=1/2, m' = n/2.
        decay = Decimal(-1).exp()
        n = (3 + 5 * decay) / 16
        m = (3 + 5 * (1 - decay)) / 16
        for value, center in zip((n, m), result.enclosure.center_mol):
            assert abs(F(value) - center) <= result.enclosure.radius_mol


def test_diffusion_partition_volume_and_orientation_against_analytic_solution():
    left = Compartment("left", ChemicalSystem([A], [], volume_L=3.0))
    right = Compartment("right", ChemicalSystem([A], [], volume_L=2.0))
    edge = InterfaceTransfer("edge", "left", "right", A, A, 0.125, partition=1.5)
    world = CoupledWorld([left, right], [edge])
    _, result = _resolve(world, {"right": {A: 1.0}}, atol_mol=1e-12, rtol=1e-8)
    assert result.status == "WITHIN_TOLERANCE"
    with localcontext() as ctx:
        ctx.prec = 60
        # n_left' = 3/32 - 13/96 * n_left, initial n_left=0.
        n = Decimal(9) / 13 * (1 - (-Decimal(13) / 48).exp())
        assert abs(F(n) - result.enclosure.center_mol[0]) <= result.enclosure.radius_mol
        assert abs(F(1 - n) - result.enclosure.center_mol[1]) <= result.enclosure.radius_mol
    assert result.trials[-1].ledger.subflows[1].transfer_mol[0] < 0


def test_constant_feed_exact_polynomial_and_null_control():
    vessel = Compartment("v", ChemicalSystem([A], []))
    feed = ExternalBoundary("feed", "v", A, "feed", rate=0.125)
    for rate in (0.125, 0.0):
        world = CoupledWorld([vessel], boundaries=[replace(feed, rate=rate)])
        _, result = _resolve(world, {})
        assert result.status == "WITHIN_TOLERANCE"
        assert result.enclosure.radius_mol == 0
        assert result.enclosure.center_mol == (2 * F(rate),)
        assert len(result.trials) == 1


def test_replay_binds_contract_and_every_attempt_even_below_replay_tolerance():
    from experiments.sandbox_foundation.green_endpoint import verify_endpoint

    world, initial = _six_cells()
    contract, result = _resolve(world, initial, max_steps=2)
    assert verify_endpoint(world, initial, contract, result)
    assert not verify_endpoint(world, {}, contract, result)
    assert not verify_endpoint(world, initial, replace(contract, max_steps=4), result)
    assert not verify_endpoint(world, initial, replace(contract, rtol=0.0), result)
    assert not verify_endpoint(world, initial, contract, replace(result, trials=result.trials[1:]))
    trial = result.trials[0]
    ledger = trial.ledger
    row = ledger.subflows[0]
    tampered = replace(row, transfer_mol=(1e-12,) + row.transfer_mol[1:])
    forged = replace(ledger, subflows=(tampered,) + ledger.subflows[1:])
    trials = (replace(trial, ledger=forged),) + result.trials[1:]
    assert not verify_endpoint(world, initial, contract, replace(result, trials=trials))
    assert not verify_endpoint(world, initial, contract, replace(result, status="WITHIN_TOLERANCE"))


def test_refuse_model_outside_positive_affine_domain():
    vessel = Compartment("v", ChemicalSystem([A], []))
    sink = ExternalBoundary("sink", "v", A, "feed", rate=-0.125)
    with pytest.raises(ValueError, match="negative"):
        _resolve(CoupledWorld([vessel], boundaries=[sink]), {"v": {A: 0.125}})
    rx = Reaction("join", ((A2, 1), (A, -2)), MassActionIrreversible(0.25))
    world = CoupledWorld([Compartment("v", ChemicalSystem([A2, A], [rx]))])
    with pytest.raises(ValueError, match="first order"):
        _resolve(world, {})


def test_guard_small_inventory_charge_and_typed_amounts():
    vessel = Compartment("v", ChemicalSystem([A], []))
    world = CoupledWorld([vessel])
    with pytest.raises(ValueError, match="unresolved numerical balance"):
        _resolve(world, {"v": {A: 1e-18}})
    for bad in (True, "0.1", float("nan")):
        with pytest.raises(ValueError, match="binary64"):
            _resolve(world, {"v": {A: bad}})
    ion = Species.of("ion", {"X": 1}, charge=1)
    with pytest.raises(ValueError, match="neutral"):
        _resolve(CoupledWorld([Compartment("v", ChemicalSystem([ion], []))]), {})


@pytest.mark.parametrize("change", [
    {"max_steps": True}, {"max_steps": 3}, {"max_steps": 64}, {"rtol": -0.1},
    {"atol_mol": 0.0}, {"atol_mol": float("nan")}, {"duration_s": float("inf")},
    {"max_terms": 0}, {"scheme": "magic"},
])
def test_malformed_budgets_are_refused(change):
    with pytest.raises(ValueError):
        _resolve(*_six_cells(), **change)


@pytest.mark.parametrize("composition", [(), (("charge", 1),), (("X", 1), ("charge", 2))])
def test_component_basis_cannot_lose_empty_or_shadowed_species(composition):
    # Every species needs an element row. "charge" names the signed charge row.
    with pytest.raises(KernelError):
        Species("A", composition, 0, A.phase)
    with pytest.raises(KernelError):
        Species.of("A", dict(composition))


def test_component_basis_rejects_reordered_labels_even_when_kernel_digest_matches():
    species = Species.of("A", {"X": 1, "Y": 2})
    system = ChemicalSystem([species], [])
    system.component_labels = ("Y", "X", "charge")
    assert system._compute_certificate() == system._model_certificate
    with pytest.raises(StaleCertificateError, match="component basis"):
        system._verify_certificate()


@pytest.mark.parametrize("target", ["system", "world"])
def test_component_basis_rederived_before_trusting_resolution(target):
    system = ChemicalSystem([A], [])
    world = CoupledWorld([Compartment("v", system)])
    (system if target == "system" else world).component_labels = ("charge",)
    with pytest.raises(ValueError, match="component basis"):
        _resolve(world, {"v": {A: 1e-18}})


def test_component_basis_preserves_distinct_synthetic_labels_and_molar_units():
    from experiments.sandbox_foundation.green_endpoint import verify_endpoint

    species = Species.of("charge", {"Charge": 1, "charge2": 2})
    world = CoupledWorld([Compartment("v", ChemicalSystem([species], []))])
    initial = {"v": {species: 0.5}}
    contract, result = _resolve(world, initial)
    assert result.endpoint_mol == (0.5,)
    trial, = result.trials
    assert dict(trial.component_resolution) == {
        k: "VERIFIED_WITHIN_RESOLUTION" for k in ("Charge", "charge2", "charge")
    }
    ledger = replace(trial.ledger, unit="mmol")
    assert not verify_endpoint(world, initial, contract, replace(result, trials=(replace(trial, ledger=ledger),)))
    with pytest.raises(ValueError, match="binary64"):
        _resolve(world, {"v": {species: "500 mmol"}})


@pytest.mark.parametrize("cache", ["labels", "matrix", "reservoir", "conserved", "slots"])
def test_coupled_component_basis_gates_the_original_integrator(cache):
    world = CoupledWorld([Compartment("v", ChemicalSystem([A], []))])
    initial = {"v": {A: 1e-18}}

    def run():
        return world.integrate(initial, duration=1.0, n_steps=1, require_certified_execution=True).receipt

    raw = run()
    assert raw.execution_identity_certified and not raw.material_balance_closed
    assert raw.component_resolution["X"] == "NUMERICALLY_UNRESOLVED_AT_REQUESTED_SCALE"
    if cache == "labels":
        world.component_labels = ("charge",)
    elif cache == "matrix":
        world._Eg[0, 0] = 0
    elif cache == "reservoir":
        world.reservoir_components = frozenset({"X"})
    elif cache == "conserved":
        world.conserved_components = ("charge",)
    else:
        world._slot["v", A] = 3
    assert world._compute_world_certificate() == world._world_certificate
    with pytest.raises(StaleCertificateError, match="component basis|slot map"):
        run()
