"""Controls frozen in docs/research/vitriol/trajectory/preregister.md."""

from dataclasses import replace
from decimal import Decimal, localcontext
from fractions import Fraction as F

import numpy as np
import pytest
from scipy.linalg import expm

from experiments.sandbox_foundation.affine_trajectory import (
    Stage,
    TrajectoryContract,
    resolve_trajectory,
    verify_trajectory,
)
from experiments.sandbox_foundation.general_coupled import (
    Compartment,
    CoupledWorld,
    ExternalBoundary,
    InterfaceTransfer,
)
from experiments.sandbox_foundation.general_kernel import (
    ChemicalSystem,
    MassActionIrreversible,
    Reaction,
    Species,
)

A = Species.of("A", {"X": 1})
B = Species.of("B", {"X": 1})
A2 = Species.of("A2", {"X": 2})
SWITCHED = TrajectoryContract(1e-5, 1e-4)
MONO = TrajectoryContract(1e-8, 1e-7, scheme="monolithic", max_terms=32)


def _vessel(key="v", species=(A,), reactions=(), volume=1.0):
    return Compartment(key, ChemicalSystem(list(species), list(reactions), volume_L=volume))


def _switch(feed=0.125):
    rx = Reaction("left", ((A, -1), (B, 1)), MassActionIrreversible(0.5))
    cells = [_vessel("left", (A, B), (rx,)), _vessel("right", (A, B))]
    valve = InterfaceTransfer("valve", "left", "right", A, A, 0.25)
    port = ExternalBoundary("add", "left", A, "feed", rate=feed)
    return (Stage(CoupledWorld(cells), (0.125, 0.375)),
            Stage(CoupledWorld(cells, [valve], [port]), (0.25, 0.5)))


def _exponential(stages):
    # A separate handwritten operator in left A,B then right A,B then constant order.
    shut = np.zeros((5, 5))
    shut[:2, 0] = [-0.5, 0.5]
    opened = shut.copy()
    opened[0] += [-0.25, 0, 0.25, 0, 0.125]
    opened[2] += [0.25, 0, -0.25, 0, 0]
    assert np.max(abs(shut @ opened - opened @ shut)) > 0
    y = np.array([1., 0., 0., 0., 1.])
    for stage in stages:
        yield y[:4]
        matrix = opened if stage.world.interfaces else shut
        for gap in stage.intervals_s:
            y = expm(gap * matrix) @ y
            yield y[:4]


def _check_frame(frame, target, budget, slack=F("2e-13")):
    ref = frame.reference
    assert frame.max_ratio_upper <= 1
    assert len(frame.amounts_mol) == len(target) == len(ref.center_mol)
    for exact, approx, center in zip(target, frame.amounts_mol, ref.center_mol):
        assert abs(F(exact) - center) <= ref.radius_mol + slack
        assert abs(F(exact) - F(approx)) <= F(budget.atol_mol) + F(budget.rtol) * abs(F(exact)) + slack


def test_switch_reversing_order_and_intermediate_faces():
    initial = {"left": {A: 1.0}}
    forward = _switch()
    ends = []
    for stages in (forward, forward[::-1]):
        result = resolve_trajectory(stages, initial, SWITCHED)
        assert result.status == "WITHIN_TOLERANCE"
        assert len(result.trials) > 1
        assert len(set(result.stage_sha256)) == 2
        for i, trial in enumerate(result.trials):
            assert trial.steps == 2**i
            assert len(trial.gaps) == 4
            assert trial.max_ratio_upper == max(f.max_ratio_upper for f in trial.frames)
            assert (trial.max_ratio_upper <= 1) == (i == len(result.trials) - 1)
        frames = result.frames
        assert [f.side for f in frames] == ["start", "sample", "end"] * 2
        assert frames[2].time_s == frames[3].time_s
        assert frames[2].amounts_mol == frames[3].amounts_mol
        assert frames[2].reference == frames[3].reference
        assert frames[2].stage_sha256 != frames[3].stage_sha256
        if stages is forward:
            assert [f.time_s for f in frames] == [0, F(1, 8), F(1, 2), F(1, 2), F(3, 4), F(5, 4)]
        for i, (frame, expected) in enumerate(zip(frames, _exponential(stages), strict=True)):
            assert frame.stage_sha256 == result.stage_sha256[i // 3]
            _check_frame(frame, expected, SWITCHED)
        ends.append(np.asarray(frames[-1].amounts_mol))
    assert np.max(abs(ends[0] - ends[1])) > 1e-3


def test_budget_exhaustion_and_provenance():
    stages = _switch()
    initial = {"left": {A: 1.0}}
    too_few = replace(SWITCHED, max_terms=1)
    short = resolve_trajectory(stages, initial, too_few)
    assert short.status == "INCOMPLETE_REFERENCE" and short.frames is None and not short.trials
    assert verify_trajectory(stages, initial, too_few, short)
    budget = replace(SWITCHED, max_steps=1)
    result = resolve_trajectory(stages, initial, budget)
    assert result.status == "INCOMPLETE_STEPS" and result.frames is None
    assert verify_trajectory(stages, initial, budget, result)
    assert not verify_trajectory(_switch(0.126), initial, budget, result)
    assert not verify_trajectory(stages, initial, replace(budget, max_terms=63), result)
    assert not verify_trajectory(stages, initial, budget, result,
                                 initial_radii_mol={"left": {A: 1e-10}})
    trial, = result.trials
    last = trial.gaps[-1]
    row = last.ledger.subflows[-1]
    changed = replace(row, after_mol=(1e-13,) + row.after_mol[1:])
    forged = replace(last.ledger, subflows=last.ledger.subflows[:-1] + (changed,))
    missing = trial.frames[:3] + trial.frames[4:]
    first = trial.frames[0]
    for mutant in (
        replace(result, status="WITHIN_TOLERANCE"),
        replace(result, stage_sha256=result.stage_sha256[::-1]),
        replace(result, trials=()),
        replace(result, trials=(replace(trial, frames=missing),)),
        replace(result, trials=(replace(trial, steps=True),)),
        replace(result, trials=(replace(trial, max_ratio_upper=F(0)),)),
        replace(result, trials=(replace(trial, frames=(replace(first, time_s=F(1)),) + trial.frames[1:]),)),
        replace(result, trials=(replace(trial, gaps=trial.gaps[:-1] + (replace(last, ledger=forged),)),)),
    ):
        assert not verify_trajectory(stages, initial, budget, mutant)


def test_weighted_amplification_and_declared_initial_and_rate_rounding():
    rx = Reaction("split", ((A2, -1), (A, 2)), MassActionIrreversible(1.0))
    world = CoupledWorld([_vessel(species=(A2, A), reactions=(rx,))])
    # In ||.||_w for w=(2,1) the change to column zero has norm 2 |dk|.
    stage = Stage(world, (0.5, 0.5, 1.0), operator_error_per_s=2e-8)
    initial = {"v": {A2: 0.5}}
    radii = {"v": {A2: 1e-7}}
    contract = TrajectoryContract(1e-6, 0, scheme="monolithic")
    result = resolve_trajectory((stage,), initial, contract, initial_radii_mol=radii)
    assert result.status == "WITHIN_TOLERANCE"
    with localcontext() as context:
        context.prec = 80
        for frame in result.frames:
            t = Decimal(frame.time_s.numerator) / frame.time_s.denominator
            assert frame.reference.initial_atom_mol == 2 * F(1e-7)
            assert (frame.reference.parameter_atom_mol > 0) == (t > 0)
            for delta in (-1, 1):
                start = Decimal("0.5") + delta * Decimal.from_float(1e-7)
                for rate in (-1, 0, 1):
                    n = start * (-(1 + rate * Decimal.from_float(1e-8)) * t).exp()
                    _check_frame(frame, (n, 2 * (start - n)), contract, F("1e-70"))
        assert 2 * (1 - (-t).exp()) > 1
    with pytest.raises(ValueError, match="perturbation"):
        resolve_trajectory((replace(stage, operator_error_per_s=1.0),), initial, contract)
    tight = replace(contract, atol_mol=1e-8, max_steps=1)
    rejected = resolve_trajectory((stage,), initial, tight, initial_radii_mol=radii)
    assert rejected.frames is None and rejected.trials[0].frames[0].max_ratio_upper > 1


@pytest.mark.parametrize("scale,initial", [(1, 0.5), (1, 0.25), (2**-10, 0.5)])
def test_stiff_reservoir_cancellation_and_scaling(scale, initial):
    port = ExternalBoundary("drain", "v", A, "fixed_activity", k_transfer=16, target_conc=scale * 0.25)
    stages = (Stage(CoupledWorld([_vessel()], boundaries=[port]), (1, 1)),)
    amounts = {"v": {A: initial * scale}}
    result = resolve_trajectory(stages, amounts, MONO)
    assert result.status == "WITHIN_TOLERANCE"
    with localcontext() as context:
        context.prec = 80
        for frame in result.frames:
            decay = Decimal(-16 * int(frame.time_s)).exp()
            n = Decimal(scale) * (Decimal("0.25") + (Decimal(initial) - Decimal("0.25")) * decay)
            _check_frame(frame, (n,), MONO, F("1e-70"))
    if initial != 0.25:
        assert len(result.frames[1].reference.degrees) > 1
        short = resolve_trajectory(stages, amounts, replace(MONO, max_subdivisions=1))
        assert short.status == "INCOMPLETE_REFERENCE" and short.frames is None
    else:
        assert result.frames[-1].reference.radius_mol == 0


def _feed(rate):
    port = ExternalBoundary("in", "v", A, "feed", rate=rate)
    return Stage(CoupledWorld([_vessel()], boundaries=[port]), (0.5,))


def test_null_constant_source_and_separate_source_error():
    for rate in (0, 0.125):
        result = resolve_trajectory((_feed(rate), _feed(rate)), {}, MONO)
        for f in result.frames:
            assert f.reference.center_mol == (f.time_s * F(rate),)
            assert f.reference.radius_mol == 0
    stage = replace(_feed(0.125), source_error_atom_mol_per_s=2**-30)
    result = resolve_trajectory((stage, _feed(0)), {}, MONO)
    assert result.frames[-1].reference.parameter_atom_mol == F(1, 2**31)


def test_refusal_outside_affine_model_or_fixed_inventory_basis():
    join = Reaction("join", ((A, -2), (A2, 1)), MassActionIrreversible(1.0))
    ion = Species.of("ion", {"X": 1}, charge=1)
    with pytest.raises(ValueError, match="neutral"):
        resolve_trajectory((Stage(CoupledWorld([_vessel(species=(ion,))]), (1,)),), {}, MONO)
    with pytest.raises(ValueError, match="first order"):
        world = CoupledWorld([_vessel(species=(A, A2), reactions=(join,))])
        resolve_trajectory((Stage(world, (1,)),), {}, MONO)
    for changed in (CoupledWorld([_vessel(volume=2.0)]), CoupledWorld([_vessel()], temperature_K=300),
                    CoupledWorld([_vessel(species=(B,))])):
        with pytest.raises(ValueError, match="basis"):
            resolve_trajectory((_feed(0), Stage(changed, (1,))), {}, MONO)
    with pytest.raises(ValueError, match="negative"):
        resolve_trajectory((_feed(-0.1),), {}, MONO)
    with pytest.raises(ValueError, match="unresolved numerical balance"):
        resolve_trajectory((_feed(0),), {"v": {A: 1e-18}}, MONO)


def test_invalid_contraction_and_schedule_budgets():
    from experiments.sandbox_foundation.affine_trajectory import _check_contraction

    for matrix in (((0, -1), (0, 0)), ((1, 0), (0, 0)), ((0, 1), (0, 1))):
        with pytest.raises(ValueError):
            _check_contraction(matrix, (1,))
    fine = _feed(0)
    for invalid in (True, -1, "1", float("inf"), float("nan")):
        with pytest.raises(ValueError):
            resolve_trajectory((fine,), {"v": {A: invalid}}, MONO)
        with pytest.raises(ValueError):
            resolve_trajectory((fine,), {}, MONO, initial_radii_mol={"v": {A: invalid}})
        with pytest.raises(ValueError):
            replace(fine, intervals_s=(invalid,))
        with pytest.raises(ValueError):
            replace(fine, operator_error_per_s=invalid)
    for invalid in (0, 3, True, 32):
        with pytest.raises(ValueError):
            replace(MONO, max_subdivisions=invalid)
    for invalid in ((), (fine,) * 17, [fine]):
        with pytest.raises(ValueError):
            resolve_trajectory(invalid, {}, MONO)


def test_terminal_relaxation_must_not_mask_intermediate_error():
    active = replace(_switch()[1], intervals_s=(1.0, 1.0))
    cells = [_vessel(key, (A, B)) for key in ("left", "right")]
    ports = [ExternalBoundary(f"{cell.name}-{sp.name}", cell.name, sp, "fixed_activity",
                              k_transfer=8, target_conc=0.25)
             for cell in cells for sp in (A, B)]
    relax = Stage(CoupledWorld(cells, boundaries=ports), (1.0,))
    result = resolve_trajectory((active, relax), {"left": {A: 1.0}}, replace(SWITCHED, max_steps=1))
    trial, = result.trials
    assert trial.frames[1].max_ratio_upper > 1
    assert trial.frames[-1].max_ratio_upper <= 1
    assert result.frames is None and result.status == "INCOMPLETE_STEPS"


def test_recenter_loss_is_carried_and_reported():
    stages = tuple(replace(_feed(rate), intervals_s=(1.0,)) for rate in (0.1, 0.2))
    result = resolve_trajectory(stages, {}, MONO)
    last = result.frames[-1].reference
    loss = abs(F(0.1) + F(0.2) - last.center_mol[0])
    assert 0 < loss <= last.numerical_atom_mol == last.radius_mol


def test_identical_rates_different_declared_source_fail_replay():
    def stage(source):
        law = MassActionIrreversible(0.5, source=source)
        rx = Reaction("decay", ((A, -1), (B, 1)), law)
        return Stage(CoupledWorld([_vessel(species=(A, B), reactions=(rx,))]), (0.5,))

    initial = {"v": {A: 1.0}}
    result = resolve_trajectory((stage("synthetic control"),), initial, MONO)
    assert result.frames
    assert not verify_trajectory((stage("different synthetic control"),), initial, MONO, result)


def test_source_pin_includes_metadata_outside_chemical_identity():
    def stage(status="NONE", elementary=True):
        a = replace(A, data_status=status)
        rx = Reaction("decay", ((a, -1), (B, 1)), MassActionIrreversible(0.5), elementary=elementary)
        return Stage(CoupledWorld([_vessel(species=(a, B), reactions=(rx,))]), (0.5,))

    initial = {"v": {A: 1.0}}
    baseline = stage()
    result = resolve_trajectory((baseline,), initial, MONO)
    for other in (stage(status="PARTIAL"), stage(elementary=False)):
        assert baseline.world._world_certificate == other.world._world_certificate
        assert not verify_trajectory((other,), initial, MONO, result)


def test_contract_and_stage_are_rechecked_before_executing():
    stage = _feed(0.125)
    object.__setattr__(stage, "source_error_atom_mol_per_s", -1.0)
    with pytest.raises(ValueError, match="nonnegative"):
        resolve_trajectory((stage,), {}, MONO)
    invalid = replace(MONO)
    object.__setattr__(invalid, "max_subdivisions", 0)
    with pytest.raises(ValueError, match="max_subdivisions"):
        resolve_trajectory((_feed(0.125),), {}, invalid)
