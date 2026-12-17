"""Compare literal and suffix-indexed BFS for the same marked proton-transfer query."""
import json
import resource
import subprocess
import sys
from time import perf_counter_ns

from experiments import vitriol_marked as marked
from experiments.principia import marked_index
from experiments.principia_benchmark import SAMPLES, _summary
from smartchem.contracts import canonical_digest


def sample(mode: str, work: int) -> dict:
    search = {"direct": marked.search, "indexed": marked_index.search}[mode]
    start = {"acid": 8, "bicarbonate": 8, "water": 8, "hydronium": 8}
    goal = {**start, "acid": 2, "bicarbonate": 2, "carbonic": 6, "lactate": 6}
    elapsed = []
    original = None
    for _ in range(1 + SAMPLES):
        before = perf_counter_ns()
        answer = search(start, goal, depth=8, work=work)
        elapsed.append(perf_counter_ns() - before)
        if original is not None and answer != original:
            raise RuntimeError("nondeterministic marked search")
        original = answer
    peak = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    if not marked.verify_search(answer, start, goal, depth=8, work=work):
        raise RuntimeError("failed independent prefix replay")
    return {
        "mode": mode, "first_ns": elapsed[0], "repeated": _summary(elapsed[1:]), "peak_rss_KiB": peak,
        "checked": {
            "work": answer.work, "status": answer.status, "routes": len(answer.routes),
            "result_digest": canonical_digest(answer),
        },
    }


def benchmark() -> dict:
    samples = []
    for work in (2, 9840):
        pair = [json.loads(subprocess.check_output(
            [sys.executable, "-m", "experiments.principia_marked_benchmark", mode, str(work)],
            text=True, timeout=60,
        )) for mode in ("direct", "indexed")]
        if pair[0]["checked"] != pair[1]["checked"]:
            raise RuntimeError("marked searches disagree")
        samples.extend(pair)
    return {
        "source": subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip(),
        "samples": samples,
    }


if __name__ == "__main__":
    if len(sys.argv) == 1:
        print(json.dumps(benchmark(), sort_keys=True, indent=2))
    else:
        print(json.dumps(sample(sys.argv[1], int(sys.argv[2]))))
