"""Single-process Linux samples. Use PYTHONPATH=. and one BLAS/OMP thread."""

import json
import os
import platform
import resource
from time import perf_counter, process_time


def measure():
    for var in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS"):
        if os.environ.get(var) != "1":
            raise SystemExit(f"set {var}=1 before launching Python")
    start = perf_counter()
    from experiments.vitriol import core, field

    print(
        json.dumps(
            {
                "import_wall_s": perf_counter() - start,
                "platform": platform.platform(),
                "threads_per_library": 1,
            }
        )
    )
    large = field.example()
    large.update(
        nx=6,
        ny=6,
        valves=[],
        walls=[],
        scheme="monolithic",
        reactive_cells=list(range(36)),
        inlet_mol_s=[0.0001] * 36,
        outlet_L_s=[0.1] * 36,
        initial_mol={n: [(i + 1) * 0.001 for i in range(36)] for n in "ABS"},
        stages=[{"steps": 6, "open": []} for _ in range(4)],
    )
    cases = [("example", field.example(), 4), ("36cell", large, 1)]
    for name, spec, repeats in cases:
        record, pin = None, None
        for i in range(repeats + 1):
            start_cpu = process_time()
            start = perf_counter()
            if i == 0:
                record = field.run(spec)
            else:
                field.replay(record, expected_sha256=pin)
            wall = perf_counter() - start
            cpu = process_time() - start_cpu
            checks = record["verification"]
            pin = checks["record_sha256"]
            result = record["result"]
            print(
                json.dumps(
                    {
                        "case": name,
                        "action": "run" if i == 0 else "replay",
                        "iteration": i,
                        "wall_s": wall,
                        "cpu_s": cpu,
                        "process_peak_rss_KiB": resource.getrusage(
                            resource.RUSAGE_SELF
                        ).ru_maxrss,
                        "runtime": checks["runtime"],
                        "record_sha256": pin,
                        "spec_sha256": checks["spec_sha256"],
                        "source_sha256": checks["source_sha256"],
                        "bytes": len(core.encode(record)),
                        "frames": len(result["frames"]),
                        "max_residual_mol": result["max_residual_mol"],
                        "state_error_estimate_mol": result["state_error_estimate_mol"],
                    },
                    sort_keys=True,
                ),
                flush=True,
            )


if __name__ == "__main__":
    measure()
