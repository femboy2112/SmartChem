"""Fresh Linux processes for the bounded provider. Requires PYTHONPATH=."""
from __future__ import annotations

import json
import os
import platform
import resource
import statistics
import subprocess
import sys
import time
import tracemalloc
from functools import lru_cache
from hashlib import sha256
from pathlib import Path

from experiments import vitriol_provider as vp
from smartchem.verification import (
    VerificationBudget,
    VerificationContext,
    VerificationPolicy,
)

CASES = {
    "empty": ({}, 5),
    "tiny": ({"A/water": 1, "A/fumarate": 1}, 1),
    "repeated": ({"A/water": 2, "B/water": 2}, 5),
    "mixed": ({s + "/" + name: 2 for s in "AB" for name in ("water", "water18", "fumarate")}, 5),
}


def request(case):
    stock, depth = CASES[case]
    return {"schema": vp.SCHEMA, "operation": "search", "initial": stock, "final": stock,
            "depth": depth, "work": 4096}


def execute(spec, reuse):
    context = VerificationContext(VerificationPolicy(budget=VerificationBudget.unlimited()))
    with context.activate():
        value = vp.run(spec, indexed=reuse)
    return vp.encode(value), context.meter.snapshot().canonical_work


def sample(spec, reuse):
    wall_us, cpu_us = [], []
    previous = None
    for _ in range(10):
        cpu, wall = time.process_time_ns(), time.perf_counter_ns()
        row = execute(spec, reuse)
        wall_us.append((time.perf_counter_ns() - wall) // 1000)
        cpu_us.append((time.process_time_ns() - cpu) // 1000)
        if previous is not None and previous != row:
            raise RuntimeError("work or result changed across trials")
        previous = row
    rss = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    result = vp.decode(row[0])["result"]
    # Separate untimed-memory and setup diagnostics, outside timed samples.
    start = time.perf_counter_ns()
    provider, _ = vp._provider()
    setup = (time.perf_counter_ns() - start) // 1000
    step = vp.history.forward_incidence
    if reuse:
        step = lru_cache(maxsize=1024)(step)
    start = time.perf_counter_ns()
    if vp._search(provider, spec, step) != result:
        raise RuntimeError("isolated search drift")
    isolated = (time.perf_counter_ns() - start) // 1000
    cache = step.cache_info()._asdict() if reuse else {}
    if reuse:
        step.cache_clear()
    tracemalloc.start()
    vp._search(provider, spec, step)
    traced = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    return {
        "indexed": reuse, "wire_sha256": sha256(row[0]).hexdigest(), "canonical_work": row[1],
        "status": result["status"], "attempts": result["work"], "route_count": len(result["routes"]),
        "wall_us": wall_us, "cpu_us": cpu_us, "peak_rss_kib": rss,
        "warm_median_us": statistics.median(wall_us[1:]), "warm_p95_us": max(wall_us[1:]),
        "warm_provider_setup_us": setup, "isolated_search_us": isolated,
        "isolated_python_bytes_retained_peak": list(traced), "cache": cache, "persistent_cache_bytes": 0,
    }


def main():
    if len(sys.argv) == 3:
        print(json.dumps(sample(request(sys.argv[1]), sys.argv[2] == "1")))
        return
    references = {}
    for name in CASES:
        spec = request(name)
        expected = execute(spec, False)
        if execute(spec, True) != expected:
            raise RuntimeError("preflight direct versus indexed drift")
        references[name] = sha256(expected[0]).hexdigest(), expected[1]
    results = {}
    for name in CASES:
        rows = []
        for index in ("0", "1"):
            env = {**os.environ, "PYTHONHASHSEED": "0", "OPENBLAS_NUM_THREADS": "1",
                   "MKL_NUM_THREADS": "1", "OMP_NUM_THREADS": "1"}
            sample_bytes = subprocess.check_output([sys.executable, __file__, name, index], env=env)
            row = json.loads(sample_bytes)
            if (row["wire_sha256"], row["canonical_work"]) != references[name]:
                raise RuntimeError("worker wire or canonical work drift")
            rows.append(row)
        results[name] = {"spec": request(name), "samples": rows}
    print(json.dumps({
        "python": platform.python_version(), "system": platform.platform(),
        "cpu": next((line.split(":")[-1].strip() for line in Path("/proc/cpuinfo").read_text().splitlines()
                     if line.startswith("model name")), "unknown"),
        "threads": 1, "source": vp._provider()[0].source.digest, "cases": results,
    }, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
