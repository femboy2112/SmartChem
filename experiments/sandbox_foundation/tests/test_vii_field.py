"""VITRIOL II field controls frozen in docs/research/vitriol/field/controls.md."""

import hashlib
import itertools
import math
from copy import deepcopy
from fractions import Fraction

import numpy as np
import pytest
from scipy.integrate import solve_ivp

from experiments.vitriol import core, field


def _world(nx=1, ny=1, **options):
    n = nx * ny
    s = field.example()
    s.update(
        nx=nx,
        ny=ny,
        dt_s=0.25,
        scheme="monolithic",
        initial_mol={k: [0] * n for k in "ABS"},
        conductance_L_s={"A": 0, "B": 0},
        reactive_cells=[],
        forward_s=0,
        reverse_s=0,
        dissolution_s=0,
        walls=[],
        valves=[],
        inlet_mol_s=[0] * n,
        outlet_L_s=[0] * n,
        stages=[{"steps": 4, "open": []}],
    )
    s.update(options)
    return s


def _stocks(frame):
    return np.array([frame["amounts_mol"][k] for k in "ABS"])


def _check_monolithic(s):
    result = field.run(s)["result"]
    assert result["state_error_estimate_mol"] <= 2e-9
    for ledger in result["ledgers"]:
        assert ledger["structural_tier"] == "STRUCTURALLY_CONSERVING"
        assert ledger["positivity"] == "HELD"
        assert ledger["max_step_residual_mol"] <= ledger["tolerance_mol"]
        assert ledger["reference_integrals"]["max_cell_species_residual_mol"] <= 1e-11
    return result


def test_analytic_feed_drain_and_reversible_equilibration():
    s = _world(cell_volume_L=0.5, inlet_mol_s=[0.0003], outlet_L_s=[0.4])
    s["initial_mol"]["A"] = [0.003]
    result = _check_monolithic(s)
    for f in result["frames"]:
        a = 0.0003 / 0.8 + (0.003 - 0.0003 / 0.8) * math.exp(-0.8 * f["time_s"])
        assert f["amounts_mol"]["A"][0] == pytest.approx(a, abs=2e-9)
        assert f["concentrations_mol_L"]["A"][0] == pytest.approx(2 * a, abs=4e-9)
    ledger = result["ledgers"][0]
    totals = ledger["reference_integrals"]
    assert totals["inlet_A_mol"] == pytest.approx([0.0003], abs=1e-14)
    assert totals["outlet_A_mol"] == pytest.approx([a - 0.003 - 0.0003], abs=1e-14)
    assert ledger["external_mol"] == pytest.approx(a - 0.003, abs=2e-9)
    assert ledger["external_mol"] < 0

    s = _world(reactive_cells=[0], forward_s=0.4, reverse_s=0.1)
    s["initial_mol"]["B"] = [0.01]
    result = _check_monolithic(s)
    for f in result["frames"]:
        a = 0.01 * (0.1 / (0.4 + 0.1)) * (1 - math.exp(-0.5 * f["time_s"]))
        np.testing.assert_allclose(
            _stocks(f).ravel(), [a, 0.01 - a, 0], atol=2e-9, rtol=0
        )
    assert result["ledgers"][0]["reference_integrals"]["A_to_B_mol"] == pytest.approx(
        [-a], abs=1e-14
    )


def test_analytic_solid_and_lossless_grains_are_not_an_input():
    s = _world(dissolution_s=0.7, cell_volume_L=0.25)
    s["initial_mol"]["S"] = [0.003]
    result = _check_monolithic(s)
    assert result["phases"] == {"A": "aqueous", "B": "aqueous", "S": "solid"}
    assert result["quantum_mol"] == 1 / 1024
    for f in result["frames"]:
        remaining = 0.003 * math.exp(-0.7 * f["time_s"])
        np.testing.assert_allclose(
            _stocks(f).ravel(), [0.003 - remaining, 0, remaining], atol=2e-9, rtol=0
        )
        assert "S" not in f["concentrations_mol_L"]
        assert Fraction(f["grains"][0], 1024) + Fraction(
            f["residual_mol"][0]
        ) == Fraction(f["amounts_mol"]["S"][0])
        assert 0 <= Fraction(f["residual_mol"][0]) < Fraction(1, 1024)
    assert result["ledgers"][0]["reference_integrals"]["S_to_A_mol"] == pytest.approx(
        [0.003 - remaining], abs=1e-14
    )
    s["grains"] = [200]
    with pytest.raises(ValueError):
        field.run(s)


def test_wall_switch_signed_face_integrals_and_mirror():
    s = _world(
        3,
        conductance_L_s={"A": 0.25, "B": 0.25},
        walls=[[1, 2]],
        valves=[[0, 1]],
        stages=[{"steps": 1, "open": []}, {"steps": 3, "open": [[0, 1]]}],
    )
    s["initial_mol"]["A"][1] = 0.01
    s["initial_mol"]["B"][0] = 0.01
    result = _check_monolithic(s)
    frames = result["frames"]
    assert [x["side"] for x in frames] == [
        "START",
        "END",
        "START",
        "SAMPLE",
        "SAMPLE",
        "END",
    ]
    assert [x["step"] for x in frames] == [0, 1, 1, 2, 3, 4]
    assert frames[1]["time_s"] == frames[2]["time_s"]
    assert core.encode(frames[1]["amounts_mol"]) == core.encode(
        frames[2]["amounts_mol"]
    )
    assert frames[1]["faces"][0]["state"] == "VALVE_CLOSED"
    assert frames[1]["faces"][0]["flux_mol_s"]["A"] == 0
    assert frames[2]["faces"][0]["state"] == "VALVE_OPEN"
    assert frames[2]["faces"][0]["flux_mol_s"] == {"A": -0.0025, "B": 0.0025, "S": 0}
    for i, f in enumerate(frames):
        assert f["index"] == i
        assert f["faces"][1]["state"] == "WALL"
        assert all(x == 0 for x in f["faces"][1]["flux_mol_s"].values())
        t = max(0, f["time_s"] - 0.25)
        moved = 0.005 * (1 - math.exp(-0.5 * t))
        assert f["amounts_mol"]["A"] == pytest.approx(
            [moved, 0.01 - moved, 0], abs=2e-9
        )
        assert f["amounts_mol"]["B"] == pytest.approx(
            [0.01 - moved, moved, 0], abs=2e-9
        )
        assert _stocks(f)[:, 2].tolist() == [0, 0, 0]
    reference = result["ledgers"][1]["reference_integrals"]
    assert reference["faces"][0]["transfer_mol"] == pytest.approx(
        {"A": -moved, "B": moved, "S": 0}, abs=1e-14
    )
    assert set(reference["faces"][1]["transfer_mol"].values()) == {0}


def test_minimum_inventory_empty_and_uniform_states():
    s = _world(2)
    assert not _stocks(_check_monolithic(s)["frames"][-1]).any()
    s["initial_mol"]["A"][0] = 1e-8
    s["conductance_L_s"]["A"] = 0.35
    final = _check_monolithic(s)["frames"][-1]
    assert final["amounts_mol"]["A"][0] == pytest.approx(
        5e-9 * (1 + math.exp(-0.7)), abs=1e-12
    )
    s = _world(
        2,
        2,
        reactive_cells=[0, 1, 2, 3],
        forward_s=0.1,
        reverse_s=0.2,
        conductance_L_s={"A": 0.6, "B": 0.35},
    )
    s["initial_mol"].update(A=[0.02] * 4, B=[0.01] * 4)
    result = _check_monolithic(s)
    for f in result["frames"]:
        np.testing.assert_allclose(
            _stocks(f), _stocks(result["frames"][0]), atol=2e-9, rtol=0
        )


def _independent_trajectory(s):
    """DOP853 with per-cell neighbor sums. No XXV geometry, rates or matrix."""
    nx, ny = s["nx"], s["ny"]
    n = nx * ny
    dt = s["dt_s"]
    v = s["cell_volume_L"]
    state = np.array([s["initial_mol"][k] for k in "ABS"], dtype=float).ravel()
    active = np.array([i in s["reactive_cells"] for i in range(n)])

    def derivative(_t, y):
        a, b, solid = y.reshape(3, n)
        convert = active * (s["forward_s"] * a - s["reverse_s"] * b)
        release = s["dissolution_s"] * solid
        flux = np.asarray(s["inlet_mol_s"]) - np.asarray(s["outlet_L_s"]) * a / v
        dy = np.array([flux + release - convert, convert, -release])
        for i in range(n):
            row, column = divmod(i, nx)
            for dr, dc in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                if 0 <= row + dr < ny and 0 <= column + dc < nx:
                    j = (row + dr) * nx + column + dc
                    if sorted([i, j]) in blocked:
                        continue
                    for m, (stock, key) in enumerate(((a, "A"), (b, "B"))):
                        dy[m, i] += (
                            s["conductance_L_s"][key] * (stock[j] - stock[i]) / v
                        )
        return dy.ravel()

    trajectory = []
    for stage in s["stages"]:
        blocked = s["walls"] + [x for x in s["valves"] if x not in stage["open"]]
        times = dt * np.arange(stage["steps"] + 1)
        reference = solve_ivp(
            derivative,
            (0, times[-1]),
            state,
            method="DOP853",
            t_eval=times,
            rtol=1e-12,
            atol=1e-16,
        )
        assert reference.success
        trajectory.extend(reference.y.T)
        state = reference.y[:, -1]
    return np.asarray(trajectory)


def test_non_square_switched_grid_with_boundaries_and_hostile_topology():
    s = field.example()
    s.update(scheme="monolithic", cell_volume_L=0.4)
    s["inlet_mol_s"][3] = 0.0002
    s["outlet_L_s"][7] = 0.14
    s["initial_mol"]["B"][4] = 0.006
    result = _check_monolithic(s)
    observations = np.array([_stocks(f).ravel() for f in result["frames"]])
    reference = _independent_trajectory(s)
    error = np.max(abs(observations - reference), axis=1)
    assert np.max(error) <= 2e-9
    np.testing.assert_allclose(
        error,
        [f["state_error_estimate_mol"] for f in result["frames"]],
        atol=2e-13,
        rtol=0,
    )
    assert result["state_error_estimate_mol"] == pytest.approx(np.max(error), abs=2e-13)
    s["stages"][1]["open"] = []
    mutant = _independent_trajectory(s)
    delta = np.max(abs(observations - mutant))
    print(
        "switched_grid DOP853 max discrepancy mol", max(error), "closed mutant", delta
    )
    assert delta > 1e-7


def test_neumann_strip_spatial_convergence():
    errors = []
    for n in (2, 4, 8):
        s = _world(
            n,
            cell_volume_L=1 / n,
            dt_s=1,
            stages=[{"steps": 1, "open": []}],
            conductance_L_s={"A": 0.02 * n, "B": 0},
        )
        cosine = np.cos(math.pi * (np.arange(n) + 0.5) / n)
        s["initial_mol"]["A"] = ((0.05 + 0.02 * cosine) / n).tolist()
        final = _check_monolithic(s)["frames"][-1]
        a = np.array(final["amounts_mol"]["A"])
        rate = 4 * 0.02 * n * n * math.sin(math.pi / (2 * n)) ** 2
        discrete = (0.05 + 0.02 * math.exp(-rate) * cosine) / n
        np.testing.assert_allclose(a, discrete, atol=2e-9, rtol=0)
        continuum = 0.05 + 0.02 * math.exp(-0.02 * math.pi**2) * cosine
        errors.append(float(np.sqrt(np.mean((a * n - continuum) ** 2))))
    print("Neumann strip n=2,4,8 RMS discrepancies mol/L", errors)
    assert all(3 < a / b < 4.5 for a, b in itertools.pairwise(errors))


def test_noncommuting_splitting_convergence_and_negative_control():
    s = _world(
        2,
        reactive_cells=[1],
        forward_s=0.9,
        reverse_s=0.2,
        conductance_L_s={"A": 0.3, "B": 0.03},
    )
    s["initial_mol"]["A"][0] = 0.01
    assert _check_monolithic(s)["ledgers"][0]["commutator_norm"] > 0
    expected = _independent_trajectory(s)[-1]
    for scheme, lo, hi in (("lie", 1.7, 2.5), ("strang", 3.3, 4.8)):
        errors = []
        for steps in (4, 8, 16):
            s.update(
                scheme=scheme, dt_s=1 / steps, stages=[{"steps": steps, "open": []}]
            )
            result = field.run(s)["result"]
            last = result["frames"][-1]
            discrepancy = float(np.max(abs(_stocks(last).ravel() - expected)))
            assert discrepancy == pytest.approx(
                last["state_error_estimate_mol"], abs=2e-13
            )
            assert (
                result["state_error_estimate_mol"] >= last["state_error_estimate_mol"]
            )
            errors.append(discrepancy)
        print(scheme, "steps=4,8,16 endpoint max discrepancy mol", errors)
        assert all(lo < a / b < hi for a, b in itertools.pairwise(errors))
    s.update(reactive_cells=[], scheme="lie")
    control = field.run(s)["result"]
    assert control["ledgers"][0]["commutator_norm"] == 0
    assert control["state_error_estimate_mol"] <= 2e-9


@pytest.mark.parametrize(
    ("key", "value"),
    [
        ("nx", True),
        ("ny", 1.0),
        ("nx", 0),
        ("nx", 9),
        ("ny", 8 + 1),
        ("walls", [[3, 4]]),
        ("walls", [[0, 5]]),
        ("walls", [[0, 0]]),
        ("walls", [[0, True]]),
        ("walls", [[0.0, 1]]),
        ("walls", [[0, 1, 2]]),
        ("walls", [[2, 1]]),
        ("walls", [[11, 12]]),
        ("walls", [[-1, 0]]),
        ("walls", [[0, 1], [0, 1]]),
        ("walls", [[5, 6]]),
        ("valves", [[0, 1], [0, 1]]),
        ("valves", [[1, 2]]),
        ("stages", []),
        ("stages", [{"steps": 1, "open": []}] * 5),
        ("stages", [{"steps": 12, "open": []}, {"steps": 13, "open": []}]),
        ("stages", [{"steps": 0, "open": []}]),
        ("stages", [{"steps": True, "open": []}]),
        ("stages", [{"steps": 1, "open": [[4, 5]]}]),
        ("stages", [{"steps": 1, "open": [[5, 6], [5, 6]]}]),
        ("stages", [{"steps": 1, "open": [], "callback": "user code"}]),
        ("inlet_mol_s", [0.0011] * 12),
        ("outlet_L_s", [-0.3] * 12),
        ("initial_mol", {"A": [0] * 12, "B": [0] * 12, "S": [0.11] * 12}),
        ("initial_mol", {"A": [0] * 12, "B": [0] * 12, "S": [0] * 11}),
        ("initial_mol", {"A": [0] * 12, "B": [0] * 12, "S": [0] * 12, "C": [0] * 12}),
        ("reactive_cells", [1, 1]),
        ("reactive_cells", [12]),
        ("reactive_cells", [False]),
        ("conductance_L_s", {"A": 0.1, "B": 0.1, "S": 0.1}),
        ("conductance_L_s", {"A": 0.1, "B": float("inf")}),
        ("forward_s", False),
        ("forward_s", float("nan")),
        ("reverse_s", 1e-12),
        ("dissolution_s", -0.01),
        ("dt_s", 0.001),
        ("cell_volume_L", 0),
        ("temperature_K", 300),
        ("heat_W", 0),
        ("dt_ms", 1000),
        ("schema", "vitriol-field/2"),
        ("model", "custom"),
        ("scheme", "code"),
        ("empirical", "VALIDATED"),
        ("source_sha256", "0" * 64),
        ("nx", 1 << 2000),
        ("walls", [(0, 1)]),
    ],
)
def test_reject_unsupported_or_ambiguous_field(key, value):
    s = field.example()
    s[key] = value
    with pytest.raises(ValueError):
        field.admit(s)


def test_refuse_oversized_recursive_or_custom_objects():
    class Surprise:
        def __eq__(self, other):
            raise AssertionError("input hook was invoked")

    s = _world(6, 7)
    with pytest.raises(ValueError, match="36"):
        field.admit(s)
    s = _world()
    s["walls"] = s
    with pytest.raises(ValueError, match="deeply"):
        field.admit(s)
    for value in ([0] * 100001, "x" * (1 << 20), Surprise()):
        with pytest.raises(ValueError):
            field.admit(_world(walls=value))


def test_replay_recomputes_mutants_with_fresh_self_hash():
    s = _world(2, valves=[[0, 1]], stages=[{"open": [[0, 1]], "steps": 1}])
    s["initial_mol"]["A"][0] = 0.003
    s["conductance_L_s"]["A"] = 0.05
    record = field.run(s)
    pin = record["verification"]["record_sha256"]
    assert field.replay(record, expected_sha256=pin) == record
    s["initial_mol"]["A"][0] = 0.004
    assert record["spec"]["initial_mol"]["A"][0] == 0.003
    with pytest.raises(ValueError, match="external"):
        field.replay(field.run(s), expected_sha256=pin)
    for path, value in [
        (("verification", "empirical"), "MEASURED"),
        (("verification", "source_sha256"), "0" * 64),
        (("verification", "model_sha256"), "1" * 64),
        (("verification", "runtime", "numpy"), "unknown"),
        (("result", "frames", 1, "time_s"), 0.75),
        (("result", "frames", 1, "snapshot", "model_digest"), "0" * 64),
        (("result", "frames", 1, "faces", 0, "state"), "VALVE_CLOSED"),
        (("result", "frames", 1, "faces", 0, "flux_mol_s", "A"), 0.0),
        (("result", "frames", 1, "grains", 0), 1),
        (("result", "frames", 0, "residual_mol", 1), "1/1024"),
        (("result", "frames", 0, "amounts_mol", "A", 1), 0),
        (
            (
                "result",
                "ledgers",
                0,
                "reference_integrals",
                "faces",
                0,
                "transfer_mol",
                "A",
            ),
            -1.0,
        ),
        (("result", "ledgers", 0, "external_mol"), 1e-5),
        (("result", "state_error_estimate_mol"), 0.1),
    ]:
        mutated = deepcopy(record)
        node = mutated
        for key in path[:-1]:
            node = node[key]
        assert core.encode(node[path[-1]]) != core.encode(value)
        node[path[-1]] = value
        del mutated["verification"]["record_sha256"]
        mutated["verification"]["record_sha256"] = hashlib.sha256(
            core.encode(mutated)
        ).hexdigest()
        with pytest.raises(ValueError, match="replay mismatch"):
            field.replay(mutated)


def test_refuse_source_drift_before_and_after_execution(monkeypatch):
    monkeypatch.setattr(field, "_source_pin", lambda: "changed")
    with pytest.raises(ValueError, match="after import"):
        field.run(_world())
    calls = iter((field._IMPORTED_SOURCE, "changed"))
    monkeypatch.setattr(field, "_source_pin", lambda: next(calls))
    with pytest.raises(ValueError, match="during execution"):
        field.run(_world())


def test_full_grid_output_contract():
    s = _world(
        6,
        6,
        initial_mol={name: [(i + 1) * 0.001 for i in range(36)] for name in "ABS"},
        conductance_L_s={"A": 0.25, "B": 0.05},
        dt_s=0.5,
        reactive_cells=list(range(36)),
        forward_s=0.3,
        reverse_s=0.1,
        dissolution_s=0.2,
        inlet_mol_s=[0.0001] * 36,
        outlet_L_s=[0.1] * 36,
        stages=[{"steps": 6, "open": []} for _ in range(4)],
    )
    record = field.run(s)
    size = len(core.encode(record))
    print("36-cell monolithic record bytes", size)
    assert size < 1 << 20
    assert len(record["result"]["frames"]) == 28
    for f in record["result"]["frames"]:
        assert len(f["faces"]) == 60
        for stock, grains, remainder in zip(
            f["amounts_mol"]["S"], f["grains"], f["residual_mol"]
        ):
            assert Fraction(grains, 1024) + Fraction(remainder) == Fraction(stock)
