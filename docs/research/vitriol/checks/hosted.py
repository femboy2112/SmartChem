"""Read-only audit of one pinned Actions run. This checks metadata, not scientific validity."""

import argparse
import json
import re
import subprocess
import sys
from collections import Counter

REPO = "femboy2112/SmartChem"
GEOMETRY = "Manual real-wavefunction geometry integration"
PYSCF = "Optional PySCF backend (smoke)"
MANIFEST = "Manifest floors vs the PR base (no silent lowering)"
SCIENCE = "Live reference solver + history guards (CPython 3.12)"
JOBS = {
    "ci": {
        **{
            f"test ({v})": ("Test", "Benchmark (baseline oracles only)")
            for v in ("3.10", "3.12")
        },
        **{
            f"Wheel install matrix ({v})": (
                "Build reproducible release artifacts",
                "Install matrix",
            )
            for v in ("3.10", "3.11", "3.12", "3.13")
        },
        **{
            f"Sandbox foundation (experimental, separate from core) ({v})": (
                "Sandbox tests",
                "Sandbox probe harness",
            )
            for v in ("3.10", "3.12")
        },
        PYSCF: (
            "Verify PySCF discovery and one real calculation",
            "Test fast suite with PySCF available (OOM-safe batched runner)",
            "Benchmark must survive the real backend",
        ),
    },
    "science": {
        SCIENCE: (
            MANIFEST,
            "Gate -- the reference solver must import (no silent skip)",
            "Pinned database bytes (vendored + installed phreeqpython), before tests",
            "Expected-red control -- one flipped byte in a COPY must fail the pin check",
            "Expected-red control -- a junit with one skip must fail check_junit",
            "Science tests (designated list, junit)",
            "Science junit -- no skip, executed >= manifest count",
            "Sandbox suite with the reference solver present (junit)",
            "Sandbox junit -- no skip, unique cases, executed >= manifest sandbox floor",
            "Pinned database bytes, after tests (nothing rewrote a vendored file)",
            "Four-lane receipt",
            "Upload receipt",
        )
    },
}


def audit(workflow, run_id, sha, event, branch, run, jobs):
    """Return all mismatches, including any incomplete, skipped or duplicate required step."""
    problems = []
    if not re.fullmatch("[a-f0-9]{40}", sha) or run["repository"]["full_name"] != REPO:
        problems.append("repository or revision")
    expected = {
        "path": f".github/workflows/{workflow}.yml",
        "event": event,
        "head_sha": sha,
        "head_branch": branch,
        "id": run_id,
        "status": "completed",
        "conclusion": "success",
    }
    problems.extend(k for k, v in expected.items() if run.get(k) != v)
    wanted = JOBS[workflow]
    if Counter(j["name"] for j in jobs) != Counter(wanted.keys()):
        problems.append("job names or multiplicity")
    if len({j["id"] for j in jobs}) != len(jobs):
        problems.append("repeated job ID")
    for job in jobs:
        name = job["name"]
        if (
            job["run_id"],
            job["run_attempt"],
            job["head_sha"],
            job["status"],
            job["conclusion"],
        ) != (run_id, run["run_attempt"], sha, "completed", "success"):
            problems.append(name)
        steps = set(wanted.get(name, ()))
        if event != "pull_request":
            steps.discard(MANIFEST)
        if name == PYSCF and event == "workflow_dispatch":
            steps.add(GEOMETRY)
        for step in sorted(steps):
            matches = [
                (s["status"], s["conclusion"])
                for s in job["steps"]
                if s["name"] == step
            ]
            if matches != [("completed", "success")]:
                problems.append(f"{name} / {step}")
    return problems


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("workflow", choices=JOBS)
    parser.add_argument("run_id", type=int)
    parser.add_argument("sha")
    parser.add_argument(
        "event", choices=("pull_request", "push", "workflow_dispatch", "schedule")
    )
    parser.add_argument("branch")
    args = parser.parse_args()

    def fetch(path):
        return json.loads(
            subprocess.check_output(
                ["gh", "api", f"repos/{REPO}/actions/runs/{args.run_id}{path}"]
            )
        )

    run = fetch("")
    response = fetch(f"/attempts/{run['run_attempt']}/jobs?per_page=100")
    jobs = response["jobs"]
    problems = audit(**vars(args), run=run, jobs=jobs)
    if len(jobs) != response["total_count"]:
        problems.append("incomplete job listing")
    current = fetch("")
    if any(
        run[key] != current[key]
        for key in ("run_attempt", "status", "conclusion", "head_sha")
    ):
        problems.append("run changed during capture")
    print(
        json.dumps(
            {
                "expected": vars(args),
                "run": {
                    k: run[k]
                    for k in (
                        "html_url",
                        "run_attempt",
                        "head_sha",
                        "head_branch",
                        "path",
                        "event",
                        "status",
                        "conclusion",
                        "updated_at",
                    )
                },
                "jobs": [
                    {
                        k: j[k]
                        for k in (
                            "name",
                            "id",
                            "head_sha",
                            "status",
                            "conclusion",
                            "steps",
                        )
                    }
                    for j in jobs
                ],
                "metadata_mismatches": problems,
            },
            indent=2,
        )
    )
    return int(bool(problems))


if __name__ == "__main__":
    sys.exit(main())
