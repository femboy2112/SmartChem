"""Offline fixed fixtures only. Never call from a server, a thread or a notebook."""

import hashlib
import json
import os
import platform
import resource
import runpy
import select
import signal
import statistics
import subprocess
import sys
import tempfile
import time
from pathlib import Path

WORKER = "experiments.vitriol.worker"
THREADS = ("OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "OMP_NUM_THREADS")
CLOCK = time.monotonic


def require(test, reason):
    if not test:
        raise RuntimeError(reason)


def isolated():
    require(sys.platform == "linux" and hasattr(os, "pidfd_open"), "needs Linux pidfds")
    require(all(os.environ.get(k) == "1" for k in THREADS), "set all BLAS threads to 1")
    require(len(os.listdir("/proc/self/task")) == 1, "needs single-threaded parent")


def child(operation, pin, request, answer, pause):
    # Both descriptors and operation names are created internally. No user CLI.
    exit_code = 30
    try:
        os.dup2(request.fileno(), 0)
        os.dup2(answer.fileno(), 1)
        if pause:
            signal.pause()
            os._exit(29)
        sys.argv = [WORKER, operation] + ([] if pin is None else [pin])
        # server imports the worker definitions. Run its real command-line
        # entry point cleanly in this child, including its Linux limit setup.
        sys.modules.pop(WORKER, None)
        try:
            runpy.run_module(WORKER, run_name="__main__")
            code = 0
        except SystemExit as stop:
            code = int(stop.code)
        for kind, ceiling in ((resource.RLIMIT_CPU, 50), (resource.RLIMIT_AS, 2 << 30)):
            limit = resource.getrlimit(kind)[0]
            require(0 <= limit <= ceiling, "worker limit absent")
        sys.stdout.flush()
        exit_code = code
    finally:
        os._exit(exit_code)


def forked(operation, raw, *, pin=None, pause=False, cancel=False, timeout=60):
    from experiments.vitriol.core import LIMIT

    isolated()
    require(operation in ("sugar-run", "sugar-replay"), "unadmitted operation")
    require(len(raw) <= LIMIT, "too large")
    deadline = CLOCK() + timeout
    with tempfile.TemporaryFile() as request, tempfile.TemporaryFile() as answer:
        request.write(raw)
        request.seek(0)
        sys.stdout.flush()
        sys.stderr.flush()
        pid = os.fork()
        if not pid:
            child(operation, pin, request, answer, pause)
        # Never fork from the threaded service. This standalone trial has
        # exactly one child. On all exception paths terminate and reap it.
        try:
            handle = os.pidfd_open(pid)
            try:
                while True:
                    if cancel:
                        raise InterruptedError("cancelled")
                    left = deadline - CLOCK()
                    if left <= 0:
                        raise TimeoutError("timed out")
                    if select.select([handle], [], [], min(0.1, left))[0]:
                        break
            finally:
                os.close(handle)
        except BaseException:
            try:
                os.kill(pid, signal.SIGKILL)
            finally:
                os.waitpid(pid, 0)
            raise
        _, status, usage = os.wait4(pid, 0)
        code = os.waitstatus_to_exitcode(status)
        answer.seek(0)
        output = answer.read(LIMIT + 1)
    require(code in (0, 2) and 0 < len(output) <= LIMIT, f"worker failure {code}")
    if code == 2:
        raise ValueError(json.loads(output)["error"])
    return output, usage.ru_maxrss


def paired(op, raw, ordinal, pin=None, refusal=False):
    from experiments.vitriol.server import execute

    data = {"input_sha256": hashlib.sha256(raw).hexdigest(), "operation": op}
    outputs = {}
    order = ["direct", "forked"] if ordinal % 2 == 0 else ["forked", "direct"]
    for mode in order:
        before = resource.getrusage(resource.RUSAGE_CHILDREN)
        start = CLOCK()
        try:
            if mode == "direct":
                payload = execute(op, raw, pin=pin)
            else:
                payload, data["fork_child_rss_kib"] = forked(op, raw, pin=pin)
            outputs[mode] = ("success", payload)
        except ValueError as error:
            outputs[mode] = ("refusal", str(error).encode())
        data[mode + "_ms"] = (CLOCK() - start) * 1000
        after = resource.getrusage(resource.RUSAGE_CHILDREN)
        data[mode + "_child_cpu_ms"] = 1000 * (
            after.ru_utime - before.ru_utime + after.ru_stime - before.ru_stime
        )
    require(outputs["forked"] == outputs["direct"], "outcome mismatch")
    result, answer = outputs["direct"]
    require((result == "refusal") == refusal, "wrong verdict")
    data["result"] = result
    data["output_sha256"] = hashlib.sha256(answer).hexdigest()
    data["first"] = order[0]
    if refusal:
        data["message"] = answer.decode()
    return data, answer


def controls(raw):
    from experiments.vitriol import sugar

    checks = {}
    for reason, options, exception in [
        ("cancel", {"cancel": True}, InterruptedError),
        ("timeout", {"timeout": 0.05}, TimeoutError),
    ]:
        try:
            forked("sugar-run", raw, pause=True, **options)
        except exception:
            try:
                os.waitpid(-1, os.WNOHANG)
            except ChildProcessError:
                checks[reason] = "reaped"
        require(reason in checks, "unexpected child after " + reason)
    # Change only the supervisor's remembered source digest. This simulates
    # a mismatch without editing files underneath other tests.
    old = sugar._IMPORTED
    try:
        sugar._IMPORTED = "0" * 64
        try:
            forked("sugar-run", raw)
        except ValueError as exc:
            require("source changed" in str(exc), "unexpected stale refusal")
            checks["stale"] = str(exc)
        require("stale" in checks, "stale digest accepted")
    finally:
        sugar._IMPORTED = old
    return checks


def main():
    isolated()
    start = CLOCK()
    from experiments.vitriol import core, server, sugar

    elapsed = (CLOCK() - start) * 1000
    isolated()
    require(server.TIMEOUT == 60, "worker supervision contract changed")
    base = dict(sugar.example(), steps=[{"op": "temperature", "value": 50}])
    raw = core.encode(base)
    output = {
        "git_head": subprocess.check_output(
            ["git", "rev-parse", "HEAD"], text=True
        ).strip(),
        "script_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        "system": platform.platform(),
        "python": sys.version,
        "threads": {key: os.environ[key] for key in THREADS},
        "parent_import_ms": elapsed,
        "preloaded_parent_rss_kib": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
        "source_sha256": sugar._IMPORTED,
        "trials": [],
    }
    for i in range(7):
        trial, receipt = paired("sugar-run", raw, i)
        output["trials"].append(trial)
    for mode in ("direct", "forked"):
        times = [x[mode + "_ms"] for x in output["trials"][1:]]
        output[mode + "_repeat_ms"] = {
            "median": statistics.median(times),
            "max": max(times),
        }
    record = core.decode(receipt)
    pin = record["verification"].pop("record_sha256")
    record["result"]["frames"][0]["active"]["crystals_g"] = 0
    fake_pin = core._sha(core.encode(record))
    record["verification"]["record_sha256"] = fake_pin
    output["controls"] = controls(raw)
    repeat = dict(base, steps=[{"op": "sugar", "value": 100}] * 24)
    for i, (label, op, request, trusted, reject) in enumerate(
        (
            ("recovery", "sugar-run", raw, None, False),
            ("24-additions", "sugar-run", core.encode(repeat), None, False),
            ("replay", "sugar-replay", receipt, pin, False),
            ("wrong-pin", "sugar-replay", receipt, "0" * 64, True),
            ("forged", "sugar-replay", core.encode(record), fake_pin, True),
            ("forged-no-pin", "sugar-replay", core.encode(record), None, True),
            ("duplicate", "sugar-run", b'{"water_g":50,' + raw[1:], None, True),
            (
                "precision",
                "sugar-run",
                raw.replace(b'"value":50', b'"value":50.000000000000001'),
                None,
                True,
            ),
            (
                "temperature",
                "sugar-run",
                raw.replace(b'"value":50', b'"value":51'),
                None,
                True,
            ),
        )
    ):
        result, actual = paired(op, request, i + 7, trusted, reject)
        if label in ("recovery", "replay"):
            require(actual == receipt, "different outputs after interruptions")
        if label == "forged-no-pin":
            require(
                "differs from its replay" in result["message"], "wrong forgery refusal"
            )
        output["controls"][label] = result
    output["parent_rss_kib"] = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    output["all_children_peak_rss_kib"] = resource.getrusage(
        resource.RUSAGE_CHILDREN
    ).ru_maxrss
    print(json.dumps(output, indent=2))


if __name__ == "__main__":
    main()
