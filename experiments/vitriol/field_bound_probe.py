"""Linux CPU timings and raw switched-field certificates for VITRIOL II."""

import json
import os
import platform
import resource
import statistics
import time
from pathlib import Path

from . import core, field, field_bound


def _measure(series, name, operation, *args, **kwargs):
    wall = time.perf_counter_ns()
    cpu = time.process_time_ns()
    result = operation(*args, **kwargs)
    series.setdefault(name, []).append({
        "cpu_ns": time.process_time_ns() - cpu,
        "wall_ns": time.perf_counter_ns() - wall,
        "process_peak_rss_KiB": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
    })
    return result


def _profile(spec):
    samples = {}
    record = _measure(samples, "field_run", field.run, spec)
    fresh = _measure(samples, "field_replay", field.replay, record)
    result = _measure(samples, "certificate_including_replay", field_bound.certificate, spec, record)
    if result["status"] != "ENCLOSED":
        raise ValueError("profile requires complete reference coverage")
    for index in range(6):
        pair = {}
        for mode in (("direct", "sparse") if index % 2 == 0 else ("sparse", "direct")):
            pair[mode] = _measure(samples, mode, field_bound._bounds, spec, fresh, direct=mode == "direct")
        if pair["direct"] != pair["sparse"] or any(result[k] != v for k, v in pair["direct"].items()):
            raise ValueError("exact proof, order, logical work or output changed")
    summary = {}
    for name in ("direct", "sparse"):
        warm = [sample["wall_ns"] for sample in samples[name][1:]]
        summary[name] = {"first_wall_ns": samples[name][0]["wall_ns"],
                         "warm_median_wall_ns": statistics.median(warm), "warm_max_wall_ns": max(warm)}
    return {
        "spec": spec,
        "runtime": fresh["verification"]["runtime"],
        "receipt": result,
        "exact_comparison": "MATCH",
        "samples": samples,
        "summary": summary,
        "floating_estimate_mol": fresh["result"]["state_error_estimate_mol"],
        "record_bytes": len(core.encode(record)),
        "certificate_bytes": len(core.encode(result)),
    }


def run():
    one = field.example()
    one.update(nx=1, ny=1, reactive_cells=[], valves=[], walls=[], forward_s=0, reverse_s=0,
               dissolution_s=0, inlet_mol_s=[0], outlet_L_s=[0], stages=[{"steps": 1, "open": []}],
               initial_mol={"A": [0.0625], "B": [0], "S": [0]})
    return {
        "probe_sha256": core._sha(Path(__file__).read_bytes()),
        "platform": platform.platform(),
        "threads": {k: os.environ.get(k) for k in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS")},
        "scope": "first invocation after imports, then five alternating repetitions, no persistent cache",
        "example": _profile(field.example()),
        "stationary": _profile(one),
    }


if __name__ == "__main__":
    print(json.dumps(run(), sort_keys=True, indent=2, allow_nan=False))
