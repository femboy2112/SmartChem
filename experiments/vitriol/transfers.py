"""Reconstruct signed per-face transfer during native tracer transport subflows.

The native solver records boundary accumulators but no internal face integrals.
This module derives the unique gradient compatible with the balanced part of
each inventory change and compares with a separate dense BDF observation.
"""

import math
from fractions import Fraction as F
from pathlib import Path

import numpy as np
from scipy.integrate import solve_ivp

from experiments.sandbox_foundation.general_coupled import CoupledWorld

from . import core, field

_LOCAL = F("1e-12")
_DENSE = F("2e-10")
_NODES, _WEIGHTS = np.polynomial.legendre.leggauss(3)


def _source():
    return core._sha(core.encode([field._source_pin(), core._sha(Path(__file__).read_bytes())]))


_IMPORTED = _source()


def _adjacency(n, edges):
    links = [[] for _ in range(n)]
    for j, (a, b) in enumerate(edges):
        links[a].append((b, j, 1))
        links[b].append((a, j, -1))
    return links


def _lift(raw, edges):
    """L p = raw minus component means. Pin one potential per component."""
    n = len(raw)
    graph = _adjacency(n, edges)
    unseen = set(range(n))
    potential, defect = [F(0)] * n, [F(0)] * n
    while unseen:
        root = min(unseen)
        unseen.remove(root)
        cells = [root]
        for i in cells:
            for j, _, _ in graph[i]:
                if j in unseen:
                    unseen.remove(j)
                    cells.append(j)
        mean = sum((raw[i] for i in cells), F(0)) / len(cells)
        for i in cells:
            defect[i] = mean
        free = cells[1:]
        # The grounded Laplacian is positive definite. Every pivot is
        # positive and rational elimination needs no numerical threshold.
        matrix = []
        for i in free:
            row = {j: F(-1) for j, _, _ in graph[i]}
            row[i] = F(len(graph[i]))
            matrix.append([row.get(j, F(0)) for j in free] + [raw[i] - mean])
        for i, pivot in enumerate(matrix):
            for row in matrix[i + 1:]:
                if row[i]:
                    scale = row[i] / pivot[i]
                    for j in range(i, len(row)):
                        row[j] -= scale * pivot[j]
        for i in reversed(range(len(free))):
            row = matrix[i]
            rest = sum(row[j] * potential[free[j]] for j in range(i + 1, len(free)))
            potential[free[i]] = (row[-1] - rest) / row[i]
    return tuple(potential[a] - potential[b] for a, b in edges), tuple(defect)


def _cycle(n, edges, values):
    """Largest fundamental cycle sum, including graphs with isolated cells."""
    links = _adjacency(n, edges)
    p = {}
    maximum = F(0)
    for root in range(n):
        if root in p:
            continue
        p[root] = F(0)
        queue = [root]
        for i in queue:
            for j, k, sign in links[i]:
                candidate = p[i] - sign * values[k]
                if j not in p:
                    p[j] = candidate
                    queue.append(j)
                maximum = max(maximum, abs(candidate - p[j]))
    return maximum


class _Witness(CoupledWorld):
    """Read the existing scheduler's inputs and outputs without adding channels."""

    def _flow(self, y, acc, which, dt, rtol, atol):
        result = super()._flow(y, acc, which, dt, rtol, atol)
        if which == "reaction":
            if result[1].tobytes() != acc.tobytes():
                raise ValueError("reaction changed a boundary accumulator")
        else:
            self.events.append((y, acc, which, dt, rtol, atol, *result))
        return result


def _dense(world, event):
    """Repeat the unaugmented solve. Observe its polynomial interpolation only."""
    y, acc, which, dt, rtol, atol, after, final_acc = event
    n = len(y)

    def derivative(t, z):
        state = z[:n]
        dy = np.zeros(n)
        if which == "both":
            dy = dy + world._reaction_rhs(state)
        transfer, flux = world._transport_rhs_and_flux(state)
        return np.concatenate([dy + transfer, flux])

    solution = solve_ivp(derivative, (0., dt), np.concatenate([y, acc]), method="BDF",
                         rtol=rtol, atol=atol, t_eval=[dt], dense_output=True)
    if (not solution.success or solution.y[:, -1].tobytes() != np.concatenate([after, final_acc]).tobytes()):
        raise ValueError("dense BDF replay changed the native subflow endpoint")
    pieces = getattr(solution.sol, "interpolants", ())
    if not 1 <= len(pieces) <= 4096:
        raise ValueError("missing dense BDF output or exceeded piece budget")
    terms, previous = [], 0.
    for piece in pieces:
        if (type(piece).__name__ != "BdfDenseOutput" or piece.t_old != previous
                or not piece.t > previous or not 1 <= piece.order <= 5):
            raise ValueError("unsupported BDF interpolation or chronology")
        half = (piece.t - previous) / 2
        nodes = previous + half * (1 + _NODES)
        terms.append(half * (piece(nodes)[:n] @ _WEIGHTS))
        previous = piece.t
    if previous != dt or not np.isfinite(terms).all():
        raise ValueError("incomplete or nonfinite BDF integral")
    integrated = [math.fsum(row) for row in zip(*terms)]
    return np.reshape(integrated, (-1, 3)), len(pieces)


def _amounts(vector):
    return {name: vector[j::3].tolist() for j, name in enumerate(field.SPECIES)}


def _check_sample(y, frame):
    if core.encode(_amounts(y)) != core.encode(frame["amounts_mol"]):
        raise ValueError("reconstruction changed a native sample")


def _upper(x):
    value = float(x)
    return math.nextafter(value, math.inf) if F(value) < x else value


def _observe(s, world, event, frame):
    before, acc, _, dt, _, _, after, updated = event
    integral, pieces = _dense(world, event)
    volume = s["cell_volume_L"]
    n = len(integral)
    cells = {c.name: i for i, c in enumerate(world.compartments)}
    external, ports = [F(0)] * n, []
    sent_external = [F(0)] * n
    difference = rounding = F(0)
    for port, old, new in zip(world.boundaries, acc, updated, strict=True):
        i = cells[port.compartment]
        q = F(float(new)) - F(float(old))
        estimate = port.rate * dt if port.mode == "feed" else -port.k_transfer * float(integral[i, 0]) / volume
        external[i] += q
        sent_external[i] += F(float(q))
        rounding = max(rounding, abs(q - F(float(q))))
        difference = max(difference, abs(q - F(estimate)), abs(F(float(q)) - F(estimate)))
        ports.append({"name": port.name, "mode": port.mode, "cell": i, "species": port.species.name,
                      "start_mol": float(old), "end_mol": float(new),
                      "transfer_mol": float(q), "dense_estimate_mol": estimate})
    faces = [{**{k: f[k] for k in ("tail", "head", "state")}, "transfer_mol": {}, "dense_estimate_mol": {}}
             for f in frame["faces"]]
    active = [(f["tail"], f["head"]) for f in faces if f["state"] in ("OPEN", "VALVE_OPEN")]
    imbalance = local = cycle = F(0)
    for j, name in enumerate(field.SPECIES):
        k = s["conductance_L_s"].get(name, 0)
        edges = active if k else []
        raw = [F(float(before[i*3 + j])) - F(float(after[i*3 + j])) + (external[i] if j == 0 else 0)
               for i in range(n)]
        flows, defects = _lift(raw, edges)
        imbalance = max(imbalance, max(map(abs, defects)))
        exact, sent = raw.copy(), raw.copy()
        if j == 0:
            sent = [x + port - ext for x, port, ext in zip(raw, sent_external, external, strict=True)]
        serialized = {}
        for (a, b), q in zip(edges, flows, strict=True):
            exact[a] -= q
            exact[b] += q
            value = float(q)
            sent[a] -= F(value)
            sent[b] += F(value)
            rounding = max(rounding, abs(q - F(value)))
            serialized[a, b] = value
        if tuple(exact) != defects:
            raise ValueError("inconsistent exact graph divergence")
        local = max(local, max(map(abs, sent)))
        cycle = max(cycle, _cycle(n, edges, [F(val) for val in serialized.values()]))
        for face in faces:
            a, b = face["tail"], face["head"]
            transfer = serialized.get((a, b), 0.)
            estimate = k * float(integral[a, j] - integral[b, j]) / volume if (a, b) in serialized else 0.
            face["transfer_mol"][name] = transfer
            face["dense_estimate_mol"][name] = estimate
            difference = max(difference, abs(F(transfer) - F(estimate)))
    if max(imbalance, local, cycle) > _LOCAL or difference > _DENSE:
        raise ValueError("unresolved transfer balance, cycle or dense comparison")
    return {
        "stage": frame["stage"], "step": frame["step"], "subflow_duration_s": dt,
        "before_transport_mol": _amounts(before), "after_transport_mol": _amounts(after),
        "faces": faces, "ports": ports, "dense_pieces": pieces,
        "max_imbalance_mol": _upper(imbalance), "max_local_mol": _upper(local),
        "max_cycle_mol": _upper(cycle), "max_rounding_mol": _upper(rounding),
        "max_dense_difference_mol": _upper(difference),
    }


def history(spec, record):
    """Return verified reconstruction diagnostics for a caller-selected tracer run."""
    if _source() != _IMPORTED:
        raise ValueError("source changed after import")
    s = field.admit(spec)
    saved = field._snapshot(record)
    core._fields(saved, "spec result verification")
    if core.encode(saved["spec"]) != core.encode(s):
        raise ValueError("unexpected tracer experiment")
    geometry, initial, segments = field._compile(s)
    if s["scheme"] == "monolithic" and geometry.reactions:
        raise ValueError("monolithic reaction and transport have no separate native subflow")
    fresh = field.replay(saved)
    pin = fresh["verification"]
    frames = iter(fresh["result"]["frames"])
    steps, diagnostics = [], []
    state = field.grid._initial_state(geometry, initial)
    for index, segment in enumerate(segments):
        native = field.grid.build_reactive_world(geometry, segment.open_valves)
        world = _Witness(native.compartments, native.interfaces, native.boundaries, temperature_K=native.temperature_K)
        if native._world_certificate != world._world_certificate:
            raise ValueError("replay world differs from native world")
        expected = [(field.grid.cell_name(cell), name) for cell in geometry.cells() for name in field.SPECIES]
        if ([(key, sp.name) for key, sp in world._slots] != expected or world._has_equilibrium
                or world.bulk_exchanges or any(face.partition != 1 for face in world.interfaces)):
            raise ValueError("unsupported tracer slot or transport basis")
        y = world._pack(state)
        _check_sample(y, next(frames))
        acc = np.zeros(len(world.boundaries))
        count = s["stages"][index]["steps"]
        dt = float(segment.duration_s) / count
        summed = F(0)
        for _ in range(count):
            world.events = []
            y, acc, _ = world._step(y, acc, dt, s["scheme"], pin["kernel"]["rtol"], pin["kernel"]["atol"])
            frame = next(frames)
            _check_sample(y, frame)
            if len(world.events) != 1:
                raise ValueError("expected exactly one transport subflow")
            step = _observe(s, world, world.events[0], frame)
            steps.append(step)
            summed += sum(F(port["transfer_mol"]) for port in step["ports"])
        original = fresh["result"]["ledgers"][index]["external_mol"]
        # Match the kernel's per-port accumulation order. Python 3.12+
        # sum(float_iterable) may round differently by using compensation.
        native_sum = 0.
        for value in acc:
            native_sum += float(value)
        if native_sum.hex() != float(original).hex() or abs(summed - F(original)) > _LOCAL:
            raise ValueError("native stage external accumulator mismatch")
        diagnostics.append({"stage": index, "world_sha256": world._world_certificate,
                            "external_mol": original, "external_difference_mol": _upper(abs(summed - F(original)))})
        state = world._unpack(y)
    if next(frames, None) is not None or _source() != _IMPORTED:
        raise ValueError("unmatched samples or source changed during execution")
    result = {
        "schema": "vitriol-transfers/1", "status": "RECONSTRUCTED",
        "source_sha256": _IMPORTED, "record_sha256": pin["record_sha256"],
        "spec_sha256": pin["spec_sha256"], "model_sha256": pin["model_sha256"],
        "scheme": s["scheme"], "stages": diagnostics, "steps": steps,
        "transfer": "native transport inventory gradient reconstruction, mol, positive tail to head",
        "ports": "native boundary accumulator differences in mol, positive into cell",
        "comparison": "separate BDF dense interpolation estimate with matching subflow endpoint",
        "scope": "numerical diagnostic only, internal face integrals were not stored by the native solver",
        "local_limit_mol": str(_LOCAL), "comparison_limit_mol": str(_DENSE),
    }
    result["history_sha256"] = core._sha(core.encode(result))
    return field._snapshot(result)


def verify_history(spec, record, receipt):
    """Replay every flow and compare the complete typed JSON history."""
    expected = history(spec, record)
    try:
        actual = field._snapshot(receipt)
    except ValueError:
        return False
    return core.encode(actual) == core.encode(expected)
