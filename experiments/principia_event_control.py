"""Compare the isolated #184 event-cache delta to the exact #190 production search.

Run from the repository root with both pinned git objects available. The main
process does not import either implementation. Each worker sees one temporary
export. The tracked source, environment and donor checkout stay untouched.
"""
from __future__ import annotations

import io
import json
import os
import platform
import resource
import statistics
import subprocess
import sys
import tempfile
import time
from dataclasses import asdict, fields, is_dataclass
from enum import Enum
from hashlib import sha256
from pathlib import Path
from zipfile import ZipFile

DIRECT = "f598aa2a00d73a617be53a7c6d0b7832510924ad"
DONOR = "a3cdb09b9f83c7cf1529879c00e2a466428a2030"
DELTA = (
    "smartchem/verification.py",
    "smartchem/experiment/event_search.py",
    "smartchem/experiment/event_cache.py",
)
RING = "C1=CCCC=C1"
STOCK = ("C=CC=CC=C",)
ESTER = {"max_depth": 1, "lateral_hops": 0, "max_coproduct_events": 0}
# Inclusion of repeated and varied requests in this order is intentional.
CASES = {
    "tiny": ("O", (), ("O",), {}),
    "ring": (RING, (), STOCK, {}),
    "starved": (RING, (), STOCK, {"lateral_match_budget": 1}),
    "null": ("c1ccccc1", (), (), {"lateral_hops": 2}),
    "cycle": ("C=CC(C)CC=C", (), (), {"lateral_hops": 5, "max_depth": 6}),
    "ester": ("CC(=O)OC", ("O",), ("CC(=O)O", "CO"), ESTER),
    "changed_stock": (RING, (), (), {}),
    "reversed": (RING, (), STOCK, {}),
    "cap": (RING, (), STOCK, {"max_routes": 1}),
    "second_ester": ("CCOC(=O)C", ("O",), ("CC(=O)O", "CCO"), {**ESTER, "max_routes": 1}),
    "return": (RING, (), STOCK, {}),
}
TIMED = ("tiny", "ring", "starved", "null", "cycle", "ester", "second_ester")
MODES = ("direct", "fallback", "disabled", "reuse")
_SCISSION = ("CC(=O)Nc1ccc(O)cc1", ("O", "CC(=O)O", "CC(=O)OC(=O)C"), ("Nc1ccc(O)cc1",))
OVERFLOW = {
    "both": (*_SCISSION, {"max_depth": 1}),
    "first": (*_SCISSION, {"max_depth": 1, "max_routes": 1}),
    "restore": (*_SCISSION, {"max_depth": 1}),
}


def _bytes(value):
    return json.dumps(value, separators=(",", ":"), sort_keys=True, allow_nan=False).encode()


def _literal(value):
    """Include advisory fields and type information ignored by semantic digests."""
    kind = type(value)
    name = f"{kind.__module__}.{kind.__qualname__}"
    if isinstance(value, Enum):
        return [name, _literal(value.value)]
    if is_dataclass(value):
        return [name, [[f.name, _literal(getattr(value, f.name))] for f in fields(value)]]
    if kind is tuple:
        return ["tuple", [_literal(v) for v in value]]
    if kind is frozenset:
        return ["frozenset", sorted(map(_literal, value), key=_bytes)]
    if value is None or kind in (str, int, bool, float):
        return [name, value]
    raise TypeError(f"unfrozen payload type {name}")


def digest(value):
    return sha256(_bytes(_literal(value))).hexdigest()


def _inputs(case, table=CASES):
    from smartchem.category import Bond, Molecule
    from smartchem.smiles import parse_smiles

    target, reagents, available, controls = table[case]
    m = parse_smiles(target)
    if case == "reversed":
        n = len(m.atoms)
        bonds = frozenset(Bond(n - 1 - b.j, n - 1 - b.i, b.order) for b in m.bonds)
        m = Molecule(m.atoms[::-1], bonds, m.charge, m.state)
    return m, {"reagents": tuple(map(parse_smiles, reagents)),
               "available": tuple(map(parse_smiles, available)), **controls}


def _contract(result, meter):
    from smartchem.experiment.reaction_type_oracle import (
        recognize_reaction_type_outcome,
    )

    recognition = tuple(tuple(recognize_reaction_type_outcome(s) for s in r.steps) for r in result.routes)
    return {
        "literal": digest(result), "work": digest(meter), "canonical_work": meter.canonical_work,
        "recognition": digest(recognition), "ordered_routes": [r.digest for r in result.routes],
        "receipt": asdict(result.receipt), "complete": result.receipt.complete,
    }


def _worker(mode, name):
    from smartchem.experiment.event_search import search_event_routes
    from smartchem.verification import (
        VerificationBudget,
        VerificationBudgetExceeded,
        VerificationContext,
        VerificationPolicy,
    )

    start = time.perf_counter_ns()
    cache = None
    if mode in ("disabled", "reuse"):
        from smartchem.experiment.event_cache import EventExpansionCache

        cache = EventExpansionCache(enabled=mode == "reuse")
    table = OVERFLOW if name == "overflow" else CASES
    preflight = name in ("check", "overflow")
    jobs = {k: _inputs(k, table) for k in (table if preflight else (name,))}
    setup = time.perf_counter_ns() - start

    def execute(case, budget):
        target, options = jobs[case]
        if cache is not None:
            options = {**options, "expansion_cache": cache}
        context = VerificationContext(VerificationPolicy(budget=budget))
        with context.activate():
            result = search_event_routes(target, **options)
        return result, context.meter.snapshot()

    if preflight:
        controls = {}
        for case in jobs:
            observed = _contract(*execute(case, VerificationBudget.unlimited()))
            if _contract(*execute(case, VerificationBudget.unlimited())) != observed:
                raise ValueError(f"unstable result in {case}")
            work = observed["canonical_work"]
            if work > 1:
                try:
                    execute(case, VerificationBudget(canonical_work=work - 1))
                except VerificationBudgetExceeded as exc:
                    if "canonical_work" not in str(exc):
                        raise
                else:
                    raise ValueError(f"unpaid work in {case}")
            controls[case] = observed
        if name == "overflow":
            _check_overflow(controls)
        return controls

    wall, cpu, states, frozen = [], [], [], None
    for _ in range(10):
        budget = VerificationBudget.unlimited()
        start_cpu, start = time.process_time_ns(), time.perf_counter_ns()
        result, meter = execute(name, budget)
        wall.append((time.perf_counter_ns() - start) // 1000)
        cpu.append((time.process_time_ns() - start_cpu) // 1000)
        # Recognition and literal encoding are outside the timed search.
        contract = _contract(result, meter)
        if frozen is not None and frozen != contract:
            raise ValueError(f"timed search drift in {name}")
        frozen = contract
        if cache is not None:
            states.append(asdict(cache.stats()))
    return {
        "contract": frozen, "setup_us": setup // 1000, "wall_us": wall, "cpu_us": cpu,
        "median_us": statistics.median(wall[1:]), "p95_us": max(wall[1:]),
        "median_cpu_us": statistics.median(cpu[1:]),
        "peak_rss_kib": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
        "cold_cache": states[0] if states else {}, "final_cache": states[-1] if states else {},
        "persistent_cache_bytes": 0,
    }


def _source(commit, files):
    raw = subprocess.check_output(["git", "archive", "--format=zip", commit, *files])
    with ZipFile(io.BytesIO(raw)) as archive:
        return {name: archive.read(name) for name in archive.namelist() if not name.endswith("/")}


def _export(root, files):
    for name, content in files.items():
        if not name.startswith("smartchem/") or ".." in Path(name).parts:
            raise ValueError("unexpected tracked path")
        target = root / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(content)


def _invoke(root, mode, case):
    # Isolate user site, PYTHONPATH and the working tree. Hash randomization is
    # intentionally retained by -I. Literal sets are sorted by encoded content.
    env = {**os.environ, "OPENBLAS_NUM_THREADS": "1", "OMP_NUM_THREADS": "1", "MKL_NUM_THREADS": "1"}
    raw = subprocess.check_output(
        [sys.executable, "-I", "-B", str(Path(__file__).resolve()), "--worker", mode, case],
        cwd=root, env=env, timeout=120,
    )
    return json.loads(raw)


def _check_overflow(rows):
    both, first = rows["both"], rows["first"]
    if (both != rows["restore"] or len(both["ordered_routes"]) != 2
            or len(set(both["ordered_routes"])) != 2
            or both["receipt"]["result_limit_saturated"]
            or not first["receipt"]["result_limit_saturated"] or first["complete"]
            or first["ordered_routes"] != both["ordered_routes"][:1]):
        raise ValueError("overflow prefix, truncation or restoration drift")


def experiment(*, overflow=False):
    baseline = _source(DIRECT, ("smartchem",))
    delta = _source(DONOR, DELTA)
    if set(delta) != set(DELTA):
        raise ValueError("donor projection drift")
    with tempfile.TemporaryDirectory() as directory:
        base, candidate = Path(directory) / "base", Path(directory) / "candidate"
        _export(base, baseline)
        _export(candidate, {**baseline, **delta})
        checks = "overflow" if overflow else "check"
        reference = _invoke(base, "direct", checks)
        for mode in MODES[1:]:
            if reference != _invoke(candidate, mode, checks):
                raise ValueError(f"preflight comparison failed in {mode}")
        samples = {}
        for i, case in enumerate(() if overflow else TIMED):
            samples[case] = {}
            for mode in (MODES if i % 2 == 0 else MODES[::-1]):
                row = _invoke(base if mode == "direct" else candidate, mode, case)
                if row.pop("contract") != reference[case]:
                    raise ValueError(f"timed comparison failed in {case}, {mode}")
                samples[case][mode] = row
    return {
        "baseline": DIRECT, "donor": DONOR,
        "projection": {k: sha256(v).hexdigest() for k, v in delta.items()},
        "python": platform.python_version(), "platform": platform.platform(), "blas_threads": 1,
        "contracts": reference, "samples": samples,
    }


if __name__ == "__main__":
    if len(sys.argv) == 4 and sys.argv[1] == "--worker":
        sys.path.insert(0, str(Path.cwd()))
        print(json.dumps(_worker(*sys.argv[2:]), sort_keys=True))
    elif sys.argv[1:] in ([], ["--overflow"]):
        print(json.dumps(experiment(overflow=len(sys.argv) == 2), indent=2, sort_keys=True))
    else:
        raise SystemExit("run from a trusted checkout with no arguments or --overflow")
