"""Fixed loopback workbench trial for the optional Linux supervisor."""

import json
import os
import platform
import resource
import statistics
import subprocess
import sys
import time
from contextlib import contextmanager
from hashlib import sha256
from http.client import HTTPConnection
from pathlib import Path
from threading import Event, Thread

from experiments.vitriol import core, discover, discover_plan, server, sugar

THREADS = ("OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "OMP_NUM_THREADS")


def require(accepted, why):
    if not accepted:
        raise RuntimeError(why)


@contextmanager
def live(**options):
    with server.LabServer(0, **options) as lab:
        thread = Thread(target=lab.serve_forever)
        thread.start()
        try:
            yield lab
        finally:
            lab.shutdown()
            thread.join()


def cases():
    trial = dict(sugar.example(), steps=[{"op": "temperature", "value": 50}])
    lookup = {"schema": discover.SCHEMA, "query": "CH3COOH"}
    path = {
        "schema": discover_plan.SCHEMA,
        "direction": "from",
        "start": "acetic_acid",
        "steps": [
            {"path": "vitriol-bridge/1/transfer", "next": "hydronium"},
            {
                "path": "smartchem.research/proton-transfer-v1/accept",
                "next": "carbonic",
            },
        ],
    }
    tests = []
    for op, module, spec in (
        ("sugar", sugar, trial),
        ("discover", discover, lookup),
        ("plan", discover_plan, path),
    ):
        record = module.run(spec)
        raw = core.encode(record)
        pin = record["verification"]["record_sha256"]
        require(
            core.encode(module.replay(record, expected_sha256=pin)) == raw,
            "oracle replay",
        )
        tests.extend(
            [(op + "-run", core.encode(spec), raw)] * (7 if op == "sugar" else 1)
        )
        tests.append((op + "-replay", raw, raw))
    cobalt = dict(lookup, query="CH3CoOH")
    unknown = discover.run(cobalt)
    require(
        unknown["result"]["matches"] == unknown["result"]["paths"] == [], "cobalt alias"
    )
    tests.append(("discover-run", core.encode(cobalt), core.encode(unknown)))
    return tests


def post(lab, op, body):
    req = HTTPConnection(*lab.server_address, timeout=75)
    try:
        req.request(
            "POST",
            "/api/" + op,
            body,
            {"Content-Type": "application/json", "X-Vitriol": "1"},
        )
        response = req.getresponse()
        raw = response.read()
        require(response.status == 200, (response.status, raw[:300]))
        return raw
    finally:
        req.close()


def children_cpu_ms():
    usage = resource.getrusage(resource.RUSAGE_CHILDREN)
    return (usage.ru_utime + usage.ru_stime) * 1000


def memory(pid):
    return {
        k: int(val.split()[0])
        for line in Path(f"/proc/{pid}/status").read_text().splitlines()
        for k, _, val in [line.partition(":")]
        if k in ("VmRSS", "VmHWM")
    }


def supervisor(lab):
    p = lab.warm.process
    require(p is not None and p.poll() is None, "lost supervisor")
    # Linux stat fields 14 to 17, excluding pid and the parenthesized comm.
    tail = Path(f"/proc/{p.pid}/stat").read_text().rsplit(")", 1)[1].split()
    cpu = [int(x) for x in tail[11:15]]
    return {
        "cpu_ticks": sum(cpu[:2]),
        "reaped_ticks": sum(cpu[2:]),
        "rss_kib": memory(p.pid),
        "completed": lab.warm.completed,
    }


def timed(lab, mode, op, body, expected):
    if mode == "warm":
        before = (
            supervisor(lab)
            if lab.warm.process
            else {
                "cpu_ticks": 0,
                "reaped_ticks": 0,
                "completed": 0,
            }
        )
    else:
        cpu = children_cpu_ms()
    start_cpu = time.process_time()
    start = time.monotonic()
    raw = post(lab, op, body)
    result = {
        "ms": (time.monotonic() - start) * 1000,
        "host_cpu_ms": (time.process_time() - start_cpu) * 1000,
    }
    require(raw == expected, f"wrong {mode} {op} response")
    if mode == "warm":
        after = supervisor(lab)
        require(
            after["completed"] == before["completed"] + 1,
            "fallback instead of warm child",
        )
        result["supervisor_after"] = after
        result["worker_cpu_ms"] = (
            (
                (after["cpu_ticks"] + after["reaped_ticks"])
                - (before["cpu_ticks"] + before["reaped_ticks"])
            )
            * 1000
            / os.sysconf("SC_CLK_TCK")
        )
    else:
        result["worker_cpu_ms"] = children_cpu_ms() - cpu
    return result


def sample_transient(lab, mode, case, other_pid):
    # Extra, untimed request. Polling resident pages can miss a short child.
    target = os.getpid() if mode == "direct" else lab.warm.process.pid
    stop = Event()
    samples = []

    def watch():
        while not stop.wait(0.002):
            for file in Path(f"/proc/{target}/task").glob("*/children"):
                try:
                    for pid in file.read_text().split():
                        if mode == "direct" and int(pid) == other_pid:
                            continue
                        if "VmRSS" in (usage := memory(pid)):
                            samples.append(usage["VmRSS"])
                except (ProcessLookupError, FileNotFoundError):
                    continue

    op, body, expected = case
    thread = Thread(target=watch)
    thread.start()
    try:
        require(post(lab, op, body) == expected, "wrong memory probe output")
    finally:
        stop.set()
        thread.join()
    return {"samples": len(samples), "largest_rss_kib": max(samples, default=None)}


def main():
    require(sys.platform == "linux", "Linux only")
    require(all(os.getenv(k) == "1" for k in THREADS), "need one numerical thread")
    tests = cases()
    here = Path(__file__)
    paths = [here, *sorted(Path(server.__file__).parent.glob("*.py"))]
    data = {
        "git_head": subprocess.check_output(
            ["git", "rev-parse", "HEAD"], text=True
        ).strip(),
        "source_sha256": {f.name: sha256(f.read_bytes()).hexdigest() for f in paths},
        "system": platform.platform(),
        "python": sys.version,
        "threads": {k: os.getenv(k) for k in THREADS},
        "clock_ticks_per_second": os.sysconf("SC_CLK_TCK"),
        "host_before_kib": memory(os.getpid()),
        "trials": [],
    }
    with live() as direct, live(warm_play=True) as warm:
        require(warm.warm.process is None, "supervisor already started")
        for i, (op, body, expected) in enumerate(tests):
            order = ["direct", "warm"] if i % 2 == 0 else ["warm", "direct"]
            row = {
                "operation": op,
                "request_sha256": sha256(body).hexdigest(),
                "response_sha256": sha256(expected).hexdigest(),
                "first": order[0],
            }
            for mode in order:
                lab = direct if mode == "direct" else warm
                row[mode] = timed(lab, mode, op, body, expected)
            data["trials"].append(row)
        process = warm.warm.process
        other_pid = process.pid
        data["transient"] = {
            mode: sample_transient(lab, mode, tests[0], other_pid)
            for mode, lab in (("direct", direct), ("warm", warm))
        }
        data["idle"] = supervisor(warm)
        require(data["idle"]["completed"] == len(tests) + 1, "missing jobs")
        accumulated = children_cpu_ms()
    require(process.poll() is not None, "supervisor still running")
    data["supervisor_and_children_cpu_ms"] = children_cpu_ms() - accumulated
    data["host_after_kib"] = memory(os.getpid())
    for mode in ("warm", "direct"):
        repeats = [t[mode] for t in data["trials"][1:7]]
        data[mode + "_repeat"] = {
            k: {
                "median": statistics.median(r[k] for r in repeats),
                "max": max(r[k] for r in repeats),
            }
            for k in ("ms", "worker_cpu_ms", "host_cpu_ms")
        }
    require(
        all(
            sha256(f.read_bytes()).hexdigest() == data["source_sha256"][f.name]
            for f in paths
        ),
        "source changed",
    )
    print(json.dumps(data, indent=2))


if __name__ == "__main__":
    main()
