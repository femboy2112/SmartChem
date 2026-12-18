"""Measure the separately replayed transfer receipt on both tracer splits."""

import json
import platform
import resource
import time
from hashlib import sha256
from pathlib import Path

from experiments.vitriol import core, field, transfers


def one(scheme):
    spec = {**field.example(), "scheme": scheme}
    start = time.perf_counter_ns()
    record = field.run(spec)
    field_ns = time.perf_counter_ns() - start
    before = core.encode(record)
    start = time.perf_counter_ns()
    proof = transfers.history(spec, record)
    receipt_ns = time.perf_counter_ns() - start
    if core.encode(record) != before:
        raise ValueError("original record changed")
    keys = ("max_local_mol", "max_cycle_mol", "max_imbalance_mol", "max_rounding_mol", "max_dense_difference_mol")
    return {
        "spec": spec, "receipt": proof,
        "runtime": record["verification"]["runtime"],
        "field_wall_ns": field_ns,
        "history_including_replay_wall_ns": receipt_ns,
        "record_bytes": len(before),
        "history_bytes": len(core.encode(proof)),
        "peak_process_rss_KiB": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
        "maxima": {key: max(step[key] for step in proof["steps"]) for key in keys},
    }


if __name__ == "__main__":
    print(json.dumps({
        "probe_sha256": sha256(Path(__file__).read_bytes()).hexdigest(),
        "platform": platform.platform(), "lie": one("lie"), "strang": one("strang"),
    }, separators=(",", ":"), allow_nan=False, sort_keys=True))
