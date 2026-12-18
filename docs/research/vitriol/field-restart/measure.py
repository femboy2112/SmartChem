"""Physical integration counters separated from final rendering and prefix verification."""

import json
import os
import platform
import resource
import time
from hashlib import sha256
from unittest.mock import patch

from experiments.sandbox_foundation.tests.test_vii_field_restart import scene
from experiments.vitriol import core, field, field_restart


def measure():
    spec = scene()
    expected = field.run(spec)  # warm the numeric and snapshot paths
    data = {}
    actual_integrate = field.grid.CoupledWorld.integrate
    actual_reference = field._reference_stage

    def count(name, function):
        calls, refs = [], []

        def integrate(*args, **kwargs):
            calls.append(kwargs["n_steps"])
            return actual_integrate(*args, **kwargs)

        def reference(s, model, segment, start, frames):
            refs.append(segment.name)
            return actual_reference(s, model, segment, start, frames)

        with (
            patch.object(field.grid.CoupledWorld, "integrate", integrate),
            patch.object(field, "_reference_stage", reference),
        ):
            cpu, wall = time.process_time_ns(), time.perf_counter_ns()
            result = function()
            data[name] = {
                "elapsed_us": (time.perf_counter_ns() - wall) // 1000,
                "cpu_us": (time.process_time_ns() - cpu) // 1000,
                "kernel_steps_by_call": calls,
                "affine_reference_stages": refs,
                "peak_rss_kib": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
            }
            return result

    full = count("uninterrupted", lambda: field.run(spec))
    partial = count("first_two", lambda: field_restart.advance(spec, stages=2))
    resumed = count(
        "trusted_resume",
        lambda: field_restart.advance(
            spec, checkpoint=partial.checkpoint, expected_sha256=partial.sha256
        ),
    )
    pin = count(
        "independent_prefix_replay",
        lambda: field_restart.verify(spec, partial.checkpoint),
    )
    if (
        core.encode(resumed.record) != core.encode(full)
        or core.encode(full) != core.encode(expected)
        or pin != partial.sha256
        or data["trusted_resume"]["kernel_steps_by_call"] != [1]
        or data["independent_prefix_replay"]["kernel_steps_by_call"] != [2, 3]
    ):
        raise ValueError("work or output contract disagreement")
    return {
        "measurements": data,
        "platform": platform.platform(),
        "threads": {
            n: os.getenv(n)
            for n in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS")
        },
        "runtime": full["verification"]["runtime"],
        "spec_sha256": full["verification"]["spec_sha256"],
        "source_sha256": full["verification"]["source_sha256"],
        "restart_sha256": field_restart._IMPORTED,
        "checkpoint_sha256": pin,
        "checkpoint_bytes": len(partial.checkpoint),
        "identical_native_bytes": len(core.encode(full)),
        "native_wire_sha256": sha256(core.encode(full)).hexdigest(),
    }


if __name__ == "__main__":
    print(json.dumps(measure(), indent=2, sort_keys=True))
