"""Synthetic controls for the metadata check. No network calls."""

from copy import deepcopy

import pytest

from hosted import JOBS, REPO, audit


def example(name):
    run = {
        "id": 41,
        "status": "completed",
        "conclusion": "success",
        "event": "pull_request",
        "head_sha": "a" * 40,
        "head_branch": "task",
        "repository": {"full_name": REPO},
        "path": f".github/workflows/{name}.yml",
        "run_attempt": 1,
    }
    rows = []
    for i, (job, steps) in enumerate(JOBS[name].items()):
        rows.append(
            {
                "id": 500 + i,
                "run_id": 41,
                "run_attempt": 1,
                "head_sha": run["head_sha"],
                "name": job,
                "status": "completed",
                "conclusion": "success",
                "steps": [
                    {"name": step, "status": "completed", "conclusion": "success"}
                    for step in steps
                ],
            }
        )
    return run, rows


def check(name, run, jobs, event="pull_request"):
    return audit(name, 41, "a" * 40, event, "task", run, jobs)


@pytest.mark.parametrize("name", ["ci", "science"])
def test_complete_and_mutant(name):
    run, jobs = example(name)
    assert not check(name, run, jobs)
    assert check(name, run, jobs[:-1])
    assert check(name, run, jobs + [jobs[-1]])
    for key, val in (
        ("id", 42),
        ("status", "queued"),
        ("conclusion", "cancelled"),
        ("head_sha", "b" * 40),
        ("path", "unrelated.yml"),
        ("event", "push"),
        ("repository", {"full_name": "elsewhere"}),
        ("head_branch", "other"),
    ):
        assert check(name, dict(run, **{key: val}), jobs)
    for key, val in (
        ("run_id", 42),
        ("run_attempt", 2),
        ("head_sha", "b" * 40),
        ("status", "in_progress"),
        ("conclusion", "skipped"),
        ("steps", []),
    ):
        assert check(name, run, [dict(jobs[0], **{key: val}), *jobs[1:]])
    for case in jobs:
        for step in case["steps"]:
            copy = deepcopy(jobs)
            step["conclusion"] = "skipped"
            assert check(name, run, jobs)
            step["conclusion"] = "success"
            assert jobs == copy


def test_dispatch_requires_extra_geometry_but_omits_pr_manifest_diff():
    run, jobs = example("ci")
    run["event"] = "workflow_dispatch"
    assert check("ci", run, jobs, "workflow_dispatch")
    run, jobs = example("science")
    run["event"] = "workflow_dispatch"
    step = next(s for s in jobs[0]["steps"] if s["name"].startswith("Manifest floors"))
    step["conclusion"] = "skipped"
    assert not check("science", run, jobs, "workflow_dispatch")
