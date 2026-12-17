"""Sample the two full liquid examples, retaining numerical and source evidence."""

import json
import platform
import time
from hashlib import sha256
from pathlib import Path

from experiments.vitriol import aqueous_certificate, core, instrument


def run(model):
    spec = {**instrument.aqueous_example(), "model": model}
    start = time.perf_counter_ns()
    record = instrument.run(spec)
    first = time.perf_counter_ns()
    proof = aqueous_certificate.certificate(spec, record)
    end = time.perf_counter_ns()
    return {
        "field_run_ns": first - start, "certificate_including_replay_ns": end - first,
        "runtime": record["verification"]["runtime"], "spec": spec, "receipt": proof,
        "receipt_bytes": len(core.encode(proof)),
        "frame_count": len(record["result"]["frames"]),
        "transport_estimate_mol": record["result"]["state_error_estimate_mol"],
    }


if __name__ == "__main__":
    print(json.dumps({
        "platform": platform.platform(),
        "probe_sha256": sha256(Path(__file__).read_bytes()).hexdigest(),
        "ideal": run("acetate-ideal"), "davies": run("acetate-davies"),
    }, sort_keys=True, indent=2, allow_nan=False))
