"""Independent checks of continuous channel enclosures on switched tracer systems."""

import copy
import subprocess
import sys
from decimal import Decimal as D
from decimal import localcontext
from fractions import Fraction as F

import pytest

from experiments.vitriol import core, field, integrals


def scene(n=2):
    s = field.example()
    s.update(nx=n, ny=1, cell_volume_L=0.5, dt_s=0.25, scheme="monolithic",
             initial_mol={"A": [0.] * (n-1) + [0.0625], "B": [0.] * n, "S": [0.] * n},
             conductance_L_s={"A": 0.125, "B": 0}, reactive_cells=[], walls=[], valves=[],
             forward_s=0, reverse_s=0, dissolution_s=0, inlet_mol_s=[0] * n, outlet_L_s=[0] * n,
             stages=[{"steps": 1, "open": []}])
    return s


def covers(pair, value):
    assert D.from_float(pair[0]) <= value <= D.from_float(pair[1])
    assert pair[1] - pair[0] < 1e-12


def test_valve_negative_transfer_and_equal_clocks():
    s = scene()
    s.update(valves=[[0, 1]], stages=[{"steps": k, "open": o}
                                     for k, o in [(1, []), (2, [[0, 1]]), (1, [])]])
    record = field.run(s)
    check = integrals.certificate(s, record)
    assert check["status"] == "ENCLOSED"
    rows = check["steps"]
    assert [r["stage"] for r in rows] == [0, 1, 1, 2]
    assert [r["from_exact_s"] for r in rows] == ["0", "1/4", "1/2", "3/4"]
    assert rows[-1]["to_exact_s"] == "1"
    with localcontext() as ctx:
        ctx.prec = 74
        for i, row in enumerate(rows):
            face, = row["faces_mol"]
            assert face["B"] == [0., 0.]
            assert (face["tail"], face["head"]) == (0, 1)
            if i in (0, 3):
                assert face["state"] == "VALVE_CLOSED"
                assert face["A"] == [0., 0.]
            else:
                assert face["state"] == "VALVE_OPEN"
                decay = (-D(1)/8).exp()
                covers(face["A"], -(1 - decay) * decay**(i-1) / 32)


@pytest.mark.parametrize("mode", ["forward", "equilibrium", "release", "drain", "zero"])
def test_directional_channels(mode):
    s = scene(1)
    s["reactive_cells"] = [0]
    if mode in ("forward", "equilibrium"):
        s["forward_s"] = 0.5
    if mode == "equilibrium":
        s["reverse_s"] = 1
        s["initial_mol"]["B"][0] = 0.03125
    if mode == "release":
        s["dissolution_s"] = 0.5
        s["initial_mol"]["S"][0] = 0.0625
    if mode == "drain":
        s["outlet_L_s"] = [0.25]
        s["inlet_mol_s"] = [1/1024]
    row, = integrals.certificate(s, field.run(s))["steps"]
    cell, = row["cells_mol"]
    assert not row["faces_mol"]
    with localcontext() as ctx:
        ctx.prec = 80
        decay = 1 - (-D(1)/8).exp()
        flow = D(1)/128
        covers(cell["A_to_B"], {"forward": decay/16, "equilibrium": flow}.get(mode, D(0)))
        covers(cell["B_to_A"], flow if mode == "equilibrium" else D(0))
        covers(cell["S_to_A"], decay/16 if mode == "release" else D(0))
        covers(cell["in_A"], D(1)/4096 if mode == "drain" else D(0))
        covers(cell["out_A"], -(D(31)/512 * decay + D(1)/4096) if mode == "drain" else D(0))


def square():
    s = scene(4)
    s.update(nx=2, ny=2, reactive_cells=[0, 3], forward_s=0.375, reverse_s=0.5, dissolution_s=0.125,
             inlet_mol_s=[0., 0., 0.0001, 0.], outlet_L_s=[0.25, 0., 0., 0.],
             conductance_L_s={"A": 0.125, "B": 0.375}, valves=[[0, 2]], walls=[[0, 1]],
             stages=[{"steps": 1, "open": []}, {"steps": 2, "open": [[0, 2]]}])
    s["initial_mol"]["S"][2] = 0.015625
    s["initial_mol"]["B"][0] = 0.03125
    return s


def test_independent_ode_with_per_channel_accumulators():
    import numpy as np
    from scipy.integrate import solve_ivp

    s = square()
    result = integrals.certificate(s, field.run(s))
    assert result["status"] == "ENCLOSED"
    state = np.array([[0, 1/32, 0], [0, 0, 0], [0, 0, 1/64], [1/16, 0, 0]])
    face_order = [(0, 1), (0, 2), (1, 3), (2, 3)]
    for step, row in enumerate(result["steps"]):
        def rhs(t, y, step=step):
            z = y[:12].reshape(4, 3)
            rate = np.zeros_like(z)
            channels = []
            for i in range(4):
                a, b, solid = z[i]
                fwd, rev = (0.375*a, b/2) if i in (0, 3) else (0., 0.)
                rel = solid/8
                feed, out = (1e-4 if i == 2 else 0.), (-a/2 if i == 0 else 0.)
                rate[i] += [rev-fwd+rel+feed+out, fwd-rev, -rel]
                channels.extend([fwd, rev, rel, feed, out])
            for i, j in face_order:
                flow = (z[i, :2] - z[j, :2]) * [0.25, 0.75]
                if (i, j) == (0, 1) or (i == 0 and not step):
                    flow.fill(0)
                rate[i, :2] -= flow
                rate[j, :2] += flow
                channels.extend(flow)
            return np.r_[rate.ravel(), channels]

        answer = solve_ivp(rhs, (0, 0.25), np.r_[state.ravel(), np.zeros(28)],
                           method="DOP853", atol=1e-16, rtol=5e-14)
        assert answer.success
        state = answer.y[:12, -1]
        cells = row["cells_mol"]
        intervals = [cell[k] for cell in cells for k in ("A_to_B", "B_to_A", "S_to_A", "in_A", "out_A")]
        assert [(f["tail"], f["head"]) for f in row["faces_mol"]] == face_order
        intervals.extend(f[k] for f in row["faces_mol"] for k in ("A", "B"))
        for (lo, hi), exact in zip(intervals, answer.y[12:, -1], strict=True):
            assert lo - 1e-12 <= exact <= hi + 1e-12
            assert hi - lo < 1e-12


def test_continuous_solution_is_independent_of_numerical_splitting():
    s = square()
    direct = integrals._solve(s, direct=True)
    assert direct["status"] == "ENCLOSED"
    pins = set()
    for scheme in ("monolithic", "lie", "strang"):
        s["scheme"] = scheme
        result = integrals.certificate(s, field.run(s))
        pins.add(result["record_sha256"])
        assert all(result[k] == v for k, v in direct.items())
    assert len(pins) == 3


def test_rehash_cannot_hide_forgery(monkeypatch):
    s = square()
    record = field.run(s)
    receipt = integrals.certificate(s, record)
    assert integrals.verify(s, record, receipt)
    for mutate in [lambda a: a.pop(), lambda a: a.reverse(),
                   lambda a: a[-1]["faces_mol"][-1].update(A=[0., 0.]),
                   lambda a: a[-1]["cells_mol"][0].update(out_A=[1., 2.]),
                   lambda a: a[0].update(stage=False)]:
        forged = copy.deepcopy(receipt)
        mutate(forged["steps"])
        del forged["certificate_sha256"]
        forged["certificate_sha256"] = core._sha(core.encode(forged))
        assert not integrals.verify(s, record, forged)
    with pytest.raises(ValueError):
        integrals.certificate(scene(1), record)
    with pytest.raises(ValueError):
        integrals.certificate(s, record, expected_sha256="a"*64)
    monkeypatch.setattr(field, "replay", lambda *a, **kw: {"spec": s})
    with pytest.raises(ValueError, match="different replay"):
        integrals.certificate(s, record)
    monkeypatch.setattr(integrals, "_source", lambda: "changed")
    with pytest.raises(ValueError, match="source"):
        integrals.certificate(s, record)


def test_local_audit_rejects_wrong_direction(monkeypatch):
    channels = integrals._channels

    def reversed_face(*args):
        faces, cells = channels(*args)
        a, b = faces[-1]["A"]
        assert a < b < 0
        faces[-1]["A"] = [-b, -a]
        return faces, cells

    monkeypatch.setattr(integrals, "_channels", reversed_face)
    with pytest.raises(ValueError, match="incompatible"):
        integrals._solve(square())


def test_one_way_nonnegativity_and_zero():
    assert integrals._direction(1, F(0), F(1)) == [0., 1.]
    assert integrals._direction(-1, F(0), F(1)) == [-1., 0.]
    with pytest.raises(ValueError, match="directional"):
        integrals._direction(1, F(-2), F(1))


def test_no_partial_history_after_budget_exhaustion(monkeypatch):
    s = square()
    s["dt_s"] = 2
    s["cell_volume_L"] = 0.1
    s["conductance_L_s"] = {"A": 1, "B": 1}
    full = integrals._solve(s)
    assert full["status"] == "ENCLOSED"
    assert max(len(row["degrees"]) for row in full["steps"]) > 1
    monkeypatch.setattr(integrals.fb, "_LIMIT", full["products"] - 1)
    limited = integrals._solve(s)
    assert limited["status"] == "INCOMPLETE_REFERENCE"
    assert not limited["steps"]


@pytest.mark.parametrize("scheme", ["monolithic", "strang"])
def test_command_stdin(scheme):
    s = scene()
    s["scheme"] = scheme
    record = field.run(s)
    args = [sys.executable, "-m", "experiments.vitriol.integrals", "-", "--pin", record["verification"]["record_sha256"]]
    out = subprocess.run(args, input=core.encode(record), capture_output=True, check=True)
    assert core.encode(integrals.certificate(s, record)) + b"\n" == out.stdout
