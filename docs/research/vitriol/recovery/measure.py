"""Linux timing and footprint trial. Run from the checkout with PYTHONPATH=."""

import hashlib
import json
import math
import os
import platform
import resource
import statistics
import subprocess
import sys
import tempfile
import time
from functools import partial
from pathlib import Path


def usage():
    own = resource.getrusage(resource.RUSAGE_SELF)
    child = resource.getrusage(resource.RUSAGE_CHILDREN)
    return {
        "coordinator": own.ru_utime + own.ru_stime,
        "workers": child.ru_utime + child.ru_stime,
    }


def timed(name, operation, sample):
    initial = usage()
    start = time.perf_counter_ns()
    value = operation()
    sample[name + "_ns"] = time.perf_counter_ns() - start
    for target, seconds in usage().items():
        sample[f"{name}_{target}_cpu_s"] = seconds - initial[target]
    return value


def digest(directory):
    return {
        file.name: hashlib.sha256(file.read_bytes()).hexdigest()
        for file in sorted(directory.iterdir())
    }


def coordinator(count):
    from experiments.vitriol import core, ensemble

    spec = ensemble.example()["specs"][0]
    spec["schedule"][0]["n_steps"] = 2
    plan = {"schema": "vitriol-ensemble/1", "specs": [spec]}
    workers = []
    execute = ensemble.server.execute

    def trace(op, *args, **kwargs):
        workers.append(op)
        return execute(op, *args, **kwargs)

    ensemble.server.execute = trace
    samples = []
    for _ in range(count):
        workers.clear()
        sample = {}
        with tempfile.TemporaryDirectory() as root:
            directory = Path(root) / "trial"
            state = timed("start", partial(ensemble.start, plan, directory), sample)
            first = digest(directory)
            for operation in (ensemble.resume, ensemble.recover):
                result = timed(
                    operation.__name__,
                    partial(operation, plan, directory, pin=state["pin"]),
                    sample,
                )
                assert state == result and digest(directory) == first
            assert workers == ["run", "replay"] and state["complete"]
            stats = [file.stat() for file in directory.iterdir()]
            sample.update(
                workers=workers.copy(),
                bytes=sum(info.st_size for info in stats),
                allocated_bytes=sum(info.st_blocks * 512 for info in stats),
                coordinator_peak_KiB=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
                worker_peak_KiB=resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss,
                files=first,
            )
            samples.append(sample)
    return {"plan": core.decode(core.encode(plan)), "state": state, "samples": samples}


def trial(count):
    start = time.perf_counter_ns()
    raw = subprocess.check_output([sys.executable, __file__, str(count)], timeout=600)
    elapsed = time.perf_counter_ns() - start
    return dict(json.loads(raw), process_ns=elapsed)


def profile():
    if not __debug__:
        raise RuntimeError("assertions required")
    threads = {
        key: os.environ[key]
        for key in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS")
    }
    assert set(threads.values()) == {"1"}
    cold = trial(1)
    warm = trial(5)
    assert cold["plan"] == warm["plan"] and cold["state"] == warm["state"]
    files = cold["samples"][0]["files"]
    for sample in [*cold["samples"], *warm["samples"]]:
        assert sample.pop("files") == files
    stats = {}
    for key in warm["samples"][0]:
        if key != "workers":
            values = sorted(s[key] for s in warm["samples"])
            stats[key] = {
                "median": statistics.median(values),
                "p95": values[math.ceil(len(values) * 0.95) - 1],
            }
    return {
        "revision": subprocess.check_output(
            ["git", "rev-parse", "HEAD"], text=True
        ).strip(),
        "threads": threads,
        "linux": platform.release(),
        "machine": platform.machine(),
        "state": cold["state"],
        "plan": cold["plan"],
        "files_sha256": files,
        "fresh_process_ns": cold["process_ns"],
        "fresh": cold["samples"][0],
        "warm_process_ns": warm["process_ns"],
        "warm": warm["samples"],
        "warm_summary": stats,
    }


if __name__ == "__main__":
    data = coordinator(int(sys.argv[1])) if len(sys.argv) > 1 else profile()
    print(json.dumps(data, indent=2, sort_keys=True))
