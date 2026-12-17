from dataclasses import replace
from fractions import Fraction as F
from itertools import combinations
from random import Random

import numpy as np
import pytest

from experiments.sandbox_foundation import reactive_grid_xxv as rg
from experiments.sandbox_foundation.general_coupled import (
    Compartment,
    CoupledWorld,
    InterfaceTransfer,
)
from experiments.sandbox_foundation.general_kernel import ChemicalSystem, Species
from experiments.sandbox_foundation.green_coupled import (
    LedgerContract,
    component_residuals,
    local_residual,
    record_coupled_ledger,
    verify_coupled_ledger,
)
from experiments.sandbox_foundation.green_residual import (
    Incidence,
    cycle_discrepancy,
    flow_error_squared_bound,
    green_certificate,
    probe_stress,
    verify_green,
)

ALPHA = Species.of("alpha", {"X": 1})
BETA = Species.of("beta", {"X": 1})


def reacting_fixture():
    gate = ((0, 0), (1, 0))
    spec = rg.ReactiveGridSpec(
        2, 2, (ALPHA, BETA),
        (("alpha", rg.SyntheticConductance(0.4)), ("beta", rg.SyntheticConductance(0.07))),
        valves=(("gate", *gate),),
        sources=(((0, 1), "alpha", 0.002),),
        sinks=(((1, 1), "beta", 0.03),),
        reactions=(("convert", (("alpha", -1), ("beta", 1)), 0.2, 0.14, {(0, 1), (1, 1)}),),
    )
    initial = {(0, 1): {"alpha": 0.02}, (1, 1): {"beta": 0.03}}
    return spec, rg._initial_state(spec, initial)


def test_exact_path_controls_and_orientation():
    for distance in range(1, 9):
        edges = tuple((i, i + 1) for i in range(distance))
        graph = Incidence(distance + 1, edges)
        residual = (-1,) + (0,) * (distance - 1) + (1,)
        result = green_certificate(graph, residual)
        assert verify_green(graph, residual, result)
        assert result.flow_correctable and result.squared_norm_mol2 == distance
        reversed_graph = Incidence(distance + 1, tuple((b, a) for a, b in edges))
        assert green_certificate(reversed_graph, residual).flow == (-1,) * distance
        assert not verify_green(graph, residual, replace(result, flow=(F(0),) * distance))


def test_independent_least_squares_and_disconnected_compensation():
    graph = Incidence(5, ((0, 1), (0, 1), (1, 2), (2, 0), (3, 4)))
    residual = (-2, 4, 1, -4, 1)
    result = green_certificate(graph, residual)
    assert sum(residual) == 0 and result.harmonic == (1, 1, 1, F(-3, 2), F(-3, 2))
    assert not result.flow_correctable and verify_green(graph, residual, result)
    # Independently build the rectangular constraint and solve the minimum-norm problem by SVD.
    b = np.zeros((5, 5))
    for j, (tail, head) in enumerate(graph.edges):
        b[tail, j], b[head, j] = -1, 1
    minimum, *_ = np.linalg.lstsq(b, np.array(residual, dtype=float), rcond=None)
    assert np.allclose(minimum, np.asarray(result.flow, dtype=float), rtol=1e-13, atol=1e-13)
    assert np.dot(minimum, minimum) == pytest.approx(float(result.squared_norm_mol2))
    null = green_certificate(Incidence(2, ()), (1, -1))
    assert null.squared_norm_mol2 == 0 and not null.flow_correctable


def test_generated_graph_holdout_matches_rectangular_reference_and_interval():
    rng = Random(602)
    for n in range(1, 8):
        possible = tuple(combinations(range(n), 2))
        for _ in range(25):
            edges = tuple(rng.choice((e, e[::-1])) for e in possible if rng.random() < 0.4)
            graph = Incidence(n, edges)
            divergence = graph.divergence(tuple(rng.randrange(-5, 6) for _ in edges))
            residual = (divergence[0] + rng.randrange(-3, 4),) + divergence[1:]
            exact = green_certificate(graph, residual)
            assert verify_green(graph, residual, exact)
            b = np.zeros((n, len(edges)))
            for j, (tail, head) in enumerate(edges):
                b[tail, j], b[head, j] = -1, 1
            least_squares, *_ = np.linalg.lstsq(b, np.asarray(residual, dtype=float), rcond=None)
            assert np.allclose(least_squares, np.asarray(exact.flow, dtype=float), atol=1e-12)
            roots = {c[0] for c in graph.components()}
            active = tuple(i for i in range(n) if i not in roots)
            apertures = ((), active) if active else ((),)
            interval = probe_stress(graph, residual, 2, apertures)
            assert interval.lower_mol2 <= exact.squared_norm_mol2 <= interval.upper_mol2
            assert (interval.verdict == "WITHIN") == (exact.squared_norm_mol2 <= 2)


def test_schur_carries_hidden_forcing_and_reconstructs_every_coordinate():
    graph = Incidence(4, ((0, 1), (1, 2), (2, 3), (3, 0)))
    residual = (-2, 1, 0, 1)  # Hidden vertices carry the entire positive forcing.
    base = green_certificate(graph, residual)
    reduced = green_certificate(graph, residual, eliminate_first=(3, 1))
    assert reduced == base and verify_green(graph, residual, reduced)
    assert reduced.potential[2] != 0
    assert not verify_green(graph, (-2, 0, 0, 0), reduced)
    trial = (F(0), F(1), F(0), F(1))
    trial_flow = graph.gradient(trial)
    err = sum((z - u) ** 2 for z, u in zip(base.flow, trial_flow))
    assert 0 < err <= flow_error_squared_bound(graph, residual, trial)
    assert flow_error_squared_bound(graph, residual, reduced.potential) == 0
    with pytest.raises(ValueError, match="non-grounded"):
        green_certificate(graph, residual, eliminate_first=(0,))


def test_adaptive_stress_aperture_gives_interval_or_refuses_a_verdict():
    graph = Incidence(4, ((0, 1), (1, 2), (2, 3)))
    residual = (-1, 0, 0, 1)
    coarse = probe_stress(graph, residual, 2, ((), (1,)))
    assert coarse.verdict == "UNRESOLVED" and coarse.lower_mol2 <= 3 <= coarse.upper_mol2
    resolved = probe_stress(graph, residual, 2, ((), (1,), (1, 2, 3)))
    assert resolved.verdict == "EXCEEDS" and resolved.lower_mol2 == resolved.upper_mol2 == 3
    easy = probe_stress(graph, residual, 20, ((), (1,), (1, 2, 3)))
    assert easy.verdict == "WITHIN" and easy.apertures_used == 1
    with pytest.raises(ValueError, match="strictly expand"):
        probe_stress(graph, residual, 2, ((1,), (2,)))


@pytest.mark.parametrize("scheme", ["monolithic", "lie", "strang"])
def test_recorded_coupled_channels_replay_and_match_uninstrumented_kernel(scheme):
    spec, initial = reacting_fixture()
    world = rg.build_reactive_world(spec, {"gate"})
    contract = LedgerContract(1.0, 2, scheme, 2e-10)
    ledger = record_coupled_ledger(world, initial, contract)
    assert verify_coupled_ledger(world, initial, contract, ledger)
    assert any(any(record.reaction_mol) for record in ledger.subflows)
    assert any(any(record.transfer_mol) for record in ledger.subflows)
    assert any(record.boundary_mol[0] > 0 > record.boundary_mol[1] for record in ledger.subflows)
    for subflow in ledger.subflows:
        graph, residual = local_residual(world, subflow)
        result = green_certificate(graph, residual)
        assert max(map(abs, residual)) < F("1e-14")
        assert verify_green(graph, residual, result)
        assert max(map(abs, component_residuals(world, residual).values())) < F("1e-14")
    legacy = world.integrate(initial, duration=contract.duration_s, n_steps=contract.steps, scheme=scheme)
    expected = tuple(legacy.amounts[cell][-1][sp] for cell, sp in world._slots)
    assert ledger.subflows[-1].after_mol == pytest.approx(expected, abs=2e-10)
    assert not verify_coupled_ledger(rg.build_reactive_world(spec), initial, contract, ledger)
    assert not verify_coupled_ledger(world, initial, replace(contract, acceptance_mol=1.0), ledger)
    assert not verify_coupled_ledger(world, initial, contract, replace(ledger, unit="mol/s"))
    assert not verify_coupled_ledger(world, {}, contract, ledger)
    changed = replace(ledger.subflows[-1], before_mol=tuple(0.0 for _ in expected))
    assert not verify_coupled_ledger(world, initial, contract, replace(ledger, subflows=ledger.subflows[:-1] + (changed,)))


def test_known_analytic_transfer_and_orientation_mutation():
    spec = rg.ReactiveGridSpec(2, 1, (ALPHA,), (("alpha", rg.SyntheticConductance(0.5)),))
    world = rg.build_reactive_world(spec)
    initial = rg._initial_state(spec, {(0, 0): {"alpha": 0.02}})
    contract = LedgerContract(1.0, 1, "monolithic", 2e-10)
    ledger = record_coupled_ledger(world, initial, contract)
    subflow, = ledger.subflows
    flow, = subflow.transfer_mol
    assert flow == pytest.approx(0.01 * (1 - np.exp(-1)), abs=2e-10)
    graph, residual = local_residual(world, replace(subflow, transfer_mol=(-flow,)))
    assert sum(residual) == pytest.approx(0, abs=1e-14)
    assert float(green_certificate(graph, residual).squared_norm_mol2) == pytest.approx(4 * flow ** 2)
    mutant = replace(ledger, subflows=(replace(subflow, transfer_mol=(-flow,)),))
    assert not verify_coupled_ledger(world, initial, contract, mutant)


def test_cycle_forgery_preserves_divergence_and_is_rejected_by_edge_replay():
    spec = rg.ReactiveGridSpec(2, 2, (ALPHA,), (("alpha", rg.SyntheticConductance(0.5)),))
    world = rg.build_reactive_world(spec)
    contract = LedgerContract(1.0, 1, "monolithic", 2e-10)
    initial = rg._initial_state(spec, {cell: {"alpha": 0.02} for cell in spec.cells()})
    ledger = record_coupled_ledger(world, initial, contract)
    record, = ledger.subflows
    graph, residual = local_residual(world, record)
    assert not any(residual) and not any(record.transfer_mol)
    loop = ["c0_0", "c0_1", "c1_1", "c1_0"]
    directed = set(zip(loop, loop[1:] + loop[:1]))
    circulation = tuple(0.125 if (face.a, face.b) in directed else -0.125 for face in world.interfaces)
    forged = replace(record, transfer_mol=circulation)
    assert local_residual(world, forged)[1] == residual
    assert cycle_discrepancy(graph, tuple(map(F, circulation)), (0,) * len(circulation)) == tuple(map(F, circulation))
    assert not verify_coupled_ledger(world, initial, contract, replace(ledger, subflows=(forged,)))


def test_reaction_and_signed_boundary_mutations_have_distinct_local_witnesses():
    spec, initial = reacting_fixture()
    world = rg.build_reactive_world(spec, {"gate"})
    contract = LedgerContract(1.0, 1, "monolithic", 2e-10)
    ledger = record_coupled_ledger(world, initial, contract)
    record, = ledger.subflows
    no_rx = replace(record, reaction_mol=(0.0,) * len(record.reaction_mol))
    no_drain = replace(record, boundary_mol=(record.boundary_mol[0], 0.0))
    for mutant in (no_rx, no_drain):
        assert not verify_coupled_ledger(world, initial, contract, replace(ledger, subflows=(mutant,)))
    r_rx = local_residual(world, no_rx)[1]
    r_drain = local_residual(world, no_drain)[1]
    assert max(map(abs, r_rx)) > F("1e-4")
    assert abs(component_residuals(world, r_rx)["X"]) < F("1e-14")
    assert component_residuals(world, r_drain)["X"] < F("-1e-4")


def test_rebound_slot_lookup_is_refused_before_numerical_replay():
    spec, initial = reacting_fixture()
    world = rg.build_reactive_world(spec, {"gate"})
    contract = LedgerContract(1.0, 1, "monolithic", 2e-10)
    ledger = record_coupled_ledger(world, initial, contract)
    world._slot[world._slots[0]] = 1
    with pytest.raises(ValueError, match="slot map"):
        verify_coupled_ledger(world, initial, contract, ledger)


def test_charged_transfer_counts_local_charge_and_preserves_global_charge():
    ion = Species.of("ion", {"X": 1}, charge=-1)
    world = CoupledWorld(
        [Compartment("left", ChemicalSystem([ion], [])), Compartment("right", ChemicalSystem([ion], []))],
        [InterfaceTransfer("ion-interface", "left", "right", ion, ion, 0.2)],
    )
    initial = {"left": {ion: 0.125}}
    contract = LedgerContract(1.0, 1, "monolithic", 2e-10)
    ledger = record_coupled_ledger(world, initial, contract)
    assert verify_coupled_ledger(world, initial, contract, ledger)
    record, = ledger.subflows
    change = (record.after_mol[0] + 0.03125, record.after_mol[1])
    residual = local_residual(world, replace(record, after_mol=change))[1]
    assert component_residuals(world, residual)["charge"] == pytest.approx(-0.03125, abs=1e-14)
