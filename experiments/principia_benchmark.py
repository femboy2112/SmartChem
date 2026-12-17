"""Reproducible Linux microbenchmark for the finite VITRIOL search index."""
from __future__ import annotations

import json
import math
import platform
import resource
import statistics
import subprocess
import sys
from pathlib import Path
from time import perf_counter_ns

from experiments.principia.index import Search, Task
from experiments.principia.quotient import Machine, State, Step
from smartchem.contracts import canonical_digest

CASES = ("sparse", "null", "duplicates", "tiny")
SAMPLES = 9


def fixture(case: str) -> tuple[Machine, Task]:
    """Three rows per node. Only an uninterrupted active path can emit."""
    if case not in CASES:
        raise ValueError("unknown fixture")
    accept = Step("go", ("kept",), 1, "active")
    reject = Step("go", ("miss",), 1, "dead")
    active = (accept,) * 3 if case == "duplicates" else (reject, reject, accept)
    machine = Machine("synthetic-v1", (
        State("active", ("yes",), active),
        State("dead", ("no",), (reject,) * 3),
    ))
    task = Task("active", ("go",) * (5 if case == "duplicates" else 10),
                ("absent" if case == "null" else "yes",), 4 if case == "tiny" else 100_000, 512)
    return machine, task


def _summary(samples: list[int]) -> dict:
    return {
        "raw_ns": samples, "median_ns": statistics.median(samples),
        "p95_ns": sorted(samples)[math.ceil(0.95 * len(samples)) - 1],
    }


def _sample(case: str, indexed: bool) -> dict:
    machine, task = fixture(case)
    cold, warm = [], []
    output = None
    for _ in range(SAMPLES):
        start = perf_counter_ns()
        plan = Search(machine, task, indexed=indexed)
        page = plan.run()
        cold.append(perf_counter_ns() - start)
        if output is not None and output != page:
            raise RuntimeError("nondeterministic fresh search")
        output = page
    for _ in range(SAMPLES):
        start = perf_counter_ns()
        page = plan.run()
        warm.append(perf_counter_ns() - start)
        if output != page:
            raise RuntimeError("warm output changed")
    first = plan.run(quantum=max(1, output.work // 2))
    cursor = first.cursor
    if cursor is None:
        raise RuntimeError("no checkpoint at declared cut")
    start = perf_counter_ns()
    stop = plan.run(resume=(cursor, cursor.digest), cancelled=lambda: True)
    cancel_ns = perf_counter_ns() - start
    if stop.status != "CANCELLED" or stop.cursor != cursor:
        raise RuntimeError("cancel changed progress")
    start = perf_counter_ns()
    last = plan.run(resume=(stop.cursor, cursor.digest))
    resume_ns = perf_counter_ns() - start
    combined = (first.paths + last.paths, last.status, last.work, last.produced)
    if combined != (output.paths, output.status, output.work, output.produced):
        raise RuntimeError("page recovery changed output")
    return {
        "case": case, "indexed": indexed, "cold": _summary(cold), "warm": _summary(warm),
        "evidence": {
            "contract": output.contract, "page_digest": canonical_digest(output),
            "status": output.status, "work": output.work, "emitted": output.produced,
            "checkpoint_work": cursor.work, "checkpoint_digest": cursor.digest,
        },
        "retained_spans": plan.retained_spans, "cancel_ns": cancel_ns, "resume_ns": resume_ns,
        "peak_rss_KiB": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
    }


def benchmark() -> dict:
    results = []
    for case in CASES:
        workers = [json.loads(subprocess.check_output(
            [sys.executable, "-m", "experiments.principia_benchmark", case, mode],
            text=True, timeout=60,
        )) for mode in ("direct", "indexed")]
        if workers[0]["evidence"] != workers[1]["evidence"]:
            raise RuntimeError(f"direct and indexed disagree in {case}")
        results.extend(workers)
    limits = {}
    for name in ("memory.max", "cpu.max"):
        file = Path("/sys/fs/cgroup", name)
        if file.exists():
            limits[name] = file.read_text().strip()
    cpu = next((line.partition(":")[2].strip() for line in Path("/proc/cpuinfo").read_text().splitlines()
                if line.startswith("model name")), platform.machine())
    return {
        "schema": "smartchem.research.finite-index-benchmark.v1",
        "source": subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip(),
        "system": platform.system(), "cpu": cpu, "cgroup": limits, "python": platform.python_version(),
        "samples": SAMPLES, "results": results,
    }


if __name__ == "__main__":
    if len(sys.argv) == 1:
        print(json.dumps(benchmark(), indent=2, sort_keys=True))
    else:
        print(json.dumps(_sample(sys.argv[1], sys.argv[2] == "indexed")))
