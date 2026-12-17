"""Preregistered standalone thermal field checks. No chemical coupling."""

import hashlib
import math
from copy import deepcopy

import numpy as np
import pytest
from scipy.integrate import solve_ivp

from experiments.sandbox_foundation.references import two_node_relaxation
from experiments.vitriol import core, thermal


def _bath(cell, side, t, g):
    return {"cell": cell, "side": side, "temperature_K": t, "conductance_W_K": g}


def _strip(temperatures, contacts=None):
    s = thermal.example()
    s.update(
        nx=len(temperatures),
        ny=1,
        initial_K=temperatures,
        capacity_J_K=2,
        conductance_W_K=0.5,
        walls=[],
        valves=[],
        stages=[{"steps": 4, "open": [], "baths": contacts or []}],
    )
    return s


@pytest.mark.parametrize("hot,cold", [(308.15, 288.15), (288.15, 308.15)])
def test_two_cell_relaxation_signed_heat_and_power(hot, cold):
    s = _strip([hot, cold])
    r = thermal.run(s)
    previous = hot
    for f in r["result"]["frames"]:
        a, b = two_node_relaxation(hot, cold, 2, 2, 0.5, f["time_s"])
        assert f["temperature_K"] == pytest.approx([a, b], abs=1e-10)
        assert f["energy_J"] == pytest.approx([2 * a, 2 * b], abs=1e-9)
        flow = f["faces"][0]
        assert flow["transfer_J"] == pytest.approx(2 * (previous - a), abs=1e-9)
        assert flow["power_W"] == pytest.approx(0.5 * (a - b), abs=1e-10)
        assert f["external_J"] == 0
        previous = a
    assert r["result"]["ledgers"][0]["change_J"] == pytest.approx(0, abs=1e-9)

    for key, label in (("walls", "WALL"), ("valves", "VALVE_CLOSED")):
        isolated = thermal.run({**s, key: [[0, 1]]})
        for f in isolated["result"]["frames"]:
            assert f["temperature_K"] == [hot, cold]
            assert f["faces"][0]["state"] == label
            assert f["faces"][0]["transfer_J"] == f["faces"][0]["power_W"] == 0


def test_reservoir_contacts_integrate_separately_even_when_cancelling():
    s = _strip([288.15], [_bath(0, "N", 308.15, 0.6), _bath(0, "E", 278.15, 0.4)])
    s["capacity_J_K"] = 4
    r = thermal.run(s)
    earlier = 0
    for f in r["result"]["frames"]:
        t = f["time_s"]
        # T' = (296.15 - T)/4. Integrate T over the previous sample interval.
        end = 296.15 - 8 * math.exp(-t / 4)
        span = t - earlier
        integral = 296.15 * span - 32 * (math.exp(-earlier / 4) - math.exp(-t / 4))
        assert f["temperature_K"][0] == pytest.approx(end, abs=1e-10)
        for bath, (g, target) in zip(
            f["baths"], [(0.6, 308.15), (0.4, 278.15)], strict=True
        ):
            assert bath["power_W"] == pytest.approx(g * (target - end), abs=1e-10)
            assert bath["transfer_J"] == pytest.approx(
                g * (target * span - integral), abs=1e-9
            )
            assert bath["reservoir_change_J"] == -bath["transfer_J"]
        earlier = t
    assert r["result"]["ledgers"][0]["external_J"] == pytest.approx(
        4 * (end - 288.15), abs=1e-9
    )

    balanced = _strip([298.15], [_bath(0, "W", 308.15, 1), _bath(0, "E", 288.15, 1)])
    for f in thermal.run(balanced)["result"]["frames"][1:]:
        assert f["temperature_K"] == [298.15]
        assert f["external_J"] == 0
        assert [b["transfer_J"] for b in f["baths"]] == pytest.approx(
            [2.5, -2.5], abs=1e-9
        )


def _direct(s):
    """Independent DOP853 in absolute K with per-face J as ODE unknowns."""
    nx, ny = s["nx"], s["ny"]
    n = nx * ny
    temperatures = np.array(s["initial_K"])
    trajectory = []
    for stage in s["stages"]:
        barriers = s["walls"] + [v for v in s["valves"] if v not in stage["open"]]
        active = []
        for i in range(n):
            for j in range(i + 1, n):
                if (
                    abs(i % nx - j % nx) + abs(i // nx - j // nx) == 1
                    and [i, j] not in barriers
                ):
                    active.append((i, j))
        contacts = stage["baths"]

        def rhs(_t, y, active=active, contacts=contacts):
            powers = np.zeros(n)
            extra = []
            for i, j in active:
                difference = y[i] - y[j]
                power = difference * s["conductance_W_K"]
                powers[i] -= power
                powers[j] += power
                extra.append(power)
            for bath in contacts:
                i = bath["cell"]
                incoming = (bath["temperature_K"] - y[i]) * bath["conductance_W_K"]
                powers[i] += incoming
                extra.append(incoming)
            return np.concatenate([powers / s["capacity_J_K"], extra])

        times = s["dt_s"] * np.arange(stage["steps"] + 1)
        start = np.concatenate([temperatures, np.zeros(len(active) + len(contacts))])
        sol = solve_ivp(
            rhs,
            (0, times[-1]),
            start,
            method="DOP853",
            t_eval=times,
            rtol=1e-13,
            atol=1e-14,
        )
        assert sol.success
        for j, values in enumerate(sol.y.T):
            increments = values[n:] - sol.y[n:, max(j - 1, 0)]
            trajectory.append(
                (
                    values[:n],
                    dict(zip(active, increments[: len(active)], strict=True)),
                    increments[len(active) :],
                )
            )
        temperatures = sol.y[:n, -1]
    return trajectory


def test_switched_2d_history_against_independent_integrated_ode():
    s = thermal.example()
    result = thermal.run(s)["result"]
    frames = result["frames"]
    assert (
        result["ledgers"][0]["operator_sha256"]
        != result["ledgers"][1]["operator_sha256"]
    )
    assert frames[4]["side"] == "END" and frames[5]["side"] == "START"
    assert frames[4]["time_s"] == frames[5]["time_s"]
    assert frames[4]["temperature_K"] == frames[5]["temperature_K"]
    assert frames[4]["energy_J"] == frames[5]["energy_J"]
    assert frames[4]["baths"][0]["cell"] != frames[5]["baths"][0]["cell"]
    temperature_errors, heat_errors = [], []
    for f, (values, edges, baths) in zip(frames, _direct(s), strict=True):
        temperature_errors.extend(abs(f["temperature_K"] - values))
        for face in f["faces"]:
            expected = edges.get((face["tail"], face["head"]), 0.0)
            heat_errors.append(abs(face["transfer_J"] - expected))
        heat_errors.extend(abs([b["transfer_J"] for b in f["baths"]] - baths))
        if f["side"] == "START":
            assert f["interval_s"] == 0
            assert all(x["transfer_J"] == 0 for x in f["faces"] + f["baths"])
    assert max(temperature_errors) <= 1e-9
    assert max(heat_errors) <= 1e-8
    assert result["max_cell_residual_J"] <= 1e-9
    assert result["state_error_estimate_K"] <= 1e-10
    assert all(abs(ledger["residual_J"]) <= 1e-8 for ledger in result["ledgers"])
    s["stages"][1]["open"] = []
    mutant = _direct(s)
    delta = max(
        float(np.max(abs(f["temperature_K"] - values)))
        for f, (values, _, _) in zip(frames, mutant, strict=True)
    )
    print(
        "DOP853 discrepancies K",
        max(temperature_errors),
        "J",
        max(heat_errors),
        "closed mutant K",
        delta,
    )
    assert delta > 1e-4


def test_large_uniform_and_extreme_grid_resource_and_maximum_principle():
    s = thermal.example()
    s.update(
        nx=6,
        ny=6,
        capacity_J_K=1,
        conductance_W_K=1,
        dt_s=2,
        initial_K=[308.15] * 36,
        walls=[],
        valves=[],
        stages=[{"steps": 6, "open": [], "baths": []} for _ in range(4)],
    )
    for f in thermal.run(s)["result"]["frames"]:
        assert f["temperature_K"] == pytest.approx([308.15] * 36, abs=1e-10)
    s["initial_K"] = [278.15, 318.15] * 18
    baths = [
        _bath(i, side, target, 1)
        for side, target, cells in (
            ("N", 318.15, range(6)),
            ("W", 318.15, range(0, 36, 6)),
            ("S", 278.15, range(30, 36)),
            ("E", 278.15, range(5, 36, 6)),
        )
        for i in cells
    ]
    for stage in s["stages"]:
        stage["baths"] = baths
    r = thermal.run(s)
    print(
        "36-cell 24-contact record bytes",
        len(core.encode(r)),
        "max cell residual J",
        r["result"]["max_cell_residual_J"],
    )
    assert len(core.encode(r)) < 1 << 20
    assert len(r["result"]["frames"]) == 28
    for f in r["result"]["frames"]:
        assert (
            278.15 - 1e-10
            <= min(f["temperature_K"])
            <= max(f["temperature_K"])
            <= 318.15 + 1e-10
        )
        assert len(f["faces"]) == 60 and len(f["baths"]) == 24


@pytest.mark.parametrize(
    ("key", "value"),
    [
        ("schema", "vitriol-field/1"),
        ("initial_K", [290] * 5),
        ("initial_K", [320] * 6),
        ("initial_K", [float("nan")] * 6),
        ("initial_K", [False] * 6),
        ("initial_C", [20] * 6),
        ("walls", [[2, 3]]),
        ("walls", [[1, 4]]),
        ("valves", [[4, 1]]),
        ("conductance_W_K", 0),
        ("capacity_J_K", -1),
        ("capacity_J_K", True),
        ("dt_s", 0),
        ("dt_s", float("inf")),
        ("dt_s", 3),
        ("nx", 9),
        ("stages", [{"steps": 25, "open": [], "baths": []}]),
        ("stages", []),
        ("stages", [{"steps": 1, "open": [[0, 3]], "baths": []}]),
        ("heater_W", 1),
        ("reaction_heat_J", 1),
        ("model", "tracer"),
        ("callback", "eval"),
    ],
)
def test_refuse_unsupported_heat_wire(key, value):
    with pytest.raises(ValueError):
        thermal.admit({**thermal.example(), key: value})


@pytest.mark.parametrize(
    "contacts",
    [
        [_bath(1, "E", 298.15, 1)],
        [_bath(0, "N", 298.15, 1)] * 2,
        [_bath(3, "W", 318.16, 1)],
        [_bath(0, "W", 290, 0)],
        [_bath(True, "W", 299, 1)],
        [_bath(5, "X", 298.15, 1)],
        [_bath(6, "E", 299, 0.5)],
        [{"power_W": 20}],
    ],
)
def test_invalid_contacts(contacts):
    s = thermal.example()
    s["stages"][1]["baths"] = contacts
    with pytest.raises(ValueError):
        thermal.run(s)


def test_forged_histories_source_and_external_pins(monkeypatch):
    r = thermal.run(thermal.example())
    v = r["verification"]
    assert v["empirical"] == "UNVERIFIED" and v["uncertainty"] == "UNKNOWN"
    assert v["units"]["energy"] == "J" and v["units"]["power"] == "W"
    assert thermal.replay(r, expected_sha256=v["record_sha256"]) == r
    with pytest.raises(ValueError, match="external"):
        thermal.replay(r, expected_sha256="0" * 64)
    for path, value in (
        (("verification", "units", "conductance"), "W"),
        (("verification", "source_sha256"), "1" * 64),
        (("result", "ledgers", 1, "operator_sha256"), "0" * 64),
        (("verification", "empirical"), "MEASURED"),
        (("spec", "walls"), []),
        (("result", "frames", 4, "baths", 0, "reservoir_change_J"), 1.0),
        (("result", "frames", 1, "faces", 1, "transfer_J"), 0.0),
        (("result", "frames", 1, "temperature_K", 0), 300),
        (("result", "ledgers", 0, "external_J"), 0.0),
    ):
        modified = deepcopy(r)
        target = modified
        for key in path[:-1]:
            target = target[key]
        assert target[path[-1]] != value
        target[path[-1]] = value
        del modified["verification"]["record_sha256"]
        modified["verification"]["record_sha256"] = hashlib.sha256(
            core.encode(modified)
        ).hexdigest()
        with pytest.raises(ValueError, match="recomputation"):
            thermal.replay(modified)
    monkeypatch.setattr(thermal, "_IMPORTED", "stale")
    with pytest.raises(ValueError, match="source"):
        thermal.run(thermal.example())


@pytest.mark.parametrize(("row", "error"), [(0, "spectral"), (3, "cell energy")])
def test_independent_integral_and_state_corruption_gates(row, error, monkeypatch):
    original = thermal._stepper

    def corrupt(*args):
        action = original(*args)
        action[row, 2] += 0.01
        return action

    monkeypatch.setattr(thermal, "_stepper", corrupt)
    with pytest.raises(ValueError, match=error):
        thermal.run(_strip([308.15, 288.15]))
