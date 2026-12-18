"""Short shared-host measurements, no cross-machine acceleration claim."""

import gc
import hashlib
import platform
import resource
import statistics
import sys
import time

from experiments.vitriol import core, field, integrals


def measure(task, n):
    times = []
    outputs = set()
    for _ in range(n):
        gc.collect()
        t = time.perf_counter()
        answer = task()
        times.append(round(time.perf_counter() - t, 6))
        outputs.add(hashlib.sha256(core.encode(answer)).hexdigest())
    assert len(outputs) == 1
    return answer, {"first_s": times[0], "warm_median_s": statistics.median(times[1:]),
                    "worst_s": max(times), "all_s": times, "sha256": outputs.pop(),
                    "peak_process_KiB": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss}


def main():
    print(platform.platform(), sys.version)
    for scheme in ("strang", "monolithic"):
        s = field.example()
        s["scheme"] = scheme
        rec = field.run(s)
        cert, stats = measure(lambda s=s, rec=rec: integrals.certificate(s, rec), 3)
        print(scheme, "including replay", stats)
        print("record", rec["verification"]["record_sha256"], "bytes", len(core.encode(cert)))
        assert len(cert["steps"]) == 12
    fast, stats = measure(lambda: integrals._solve(s), 10)
    print("sparse", stats, "products", fast["products"])
    ref, stats = measure(lambda: integrals._solve(s, direct=True), 5)
    print("direct rational", stats, "products", ref["products"])
    assert core.encode(fast) == core.encode(ref)
    s.update(dt_s=2, cell_volume_L=0.1, conductance_L_s={"A": 1, "B": 1},
             stages=[{"steps": 24, "open": [[5, 6]]}])
    incomplete, stats = measure(lambda: integrals._solve(s), 2)
    print("stiff", stats, incomplete["status"], incomplete["products"], len(incomplete["steps"]))
    if not incomplete["steps"]:
        print(incomplete["reason"])


if __name__ == "__main__":
    main()
