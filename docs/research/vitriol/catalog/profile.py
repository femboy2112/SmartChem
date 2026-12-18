"""Run from a clean source root with python -m docs.research.vitriol.catalog.profile."""

import hashlib
import json
import platform
import resource
import statistics
import subprocess
import time
from contextlib import ExitStack
from http.client import HTTPConnection
from threading import Thread

from experiments.vitriol import server


def measure():
    options = ["isolated", "local"]
    result = {
        "commit": subprocess.check_output(
            ["git", "rev-parse", "HEAD"], text=True
        ).strip(),
        "python": platform.python_version(),
        "declarations": {},
    }
    with ExitStack() as stack:
        ports = {}
        for mode in options:
            http = stack.enter_context(
                server.LabServer(0, local_declarations=(mode == "local"))
            )
            thread = Thread(target=http.serve_forever)
            thread.start()
            stack.callback(thread.join)
            stack.callback(http.shutdown)
            ports[mode] = http.server_port
        for path in (
            "demos",
            "world-catalog",
            "field-example",
            "field-aqueous",
            "thermal-example",
        ):
            expected = None
            samples = {m: [] for m in options}
            for i in range(6):
                for mode in options if i % 2 == 0 else options[::-1]:
                    start = time.monotonic_ns()
                    conn = HTTPConnection("127.0.0.1", ports[mode], timeout=75)
                    conn.request("GET", "/api/" + path)
                    response = conn.getresponse()
                    raw = response.read()
                    conn.close()
                    samples[mode].append(time.monotonic_ns() - start)
                    assert response.status == 200, raw[:200]
                    expected = expected or raw
                    assert raw == expected
            result["declarations"][path] = {
                "bytes": len(expected),
                "sha256": hashlib.sha256(expected).hexdigest(),
                "samples_ns": samples,
                "warm_ns": {
                    k: {"median": statistics.median(v[1:]), "p95": max(v[1:])}
                    for k, v in samples.items()
                },
            }
    result["linux_maxrss_KiB"] = {
        k: resource.getrusage(v).ru_maxrss
        for k, v in (
            ("parent", resource.RUSAGE_SELF),
            ("largest_child", resource.RUSAGE_CHILDREN),
        )
    }
    return result


if __name__ == "__main__":
    print(json.dumps(measure(), indent=2))
