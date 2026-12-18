"""Synthetic report consistency controls. A passing fixture says nothing about a real installation."""

import json

import pytest

from experiments.sandbox_foundation.tests import test_xxv_science_status as fixture


def complete_report():
    expected = json.loads((fixture.SCIENCE / "expected_hashes.json").read_bytes())
    installed = expected["installed_phreeqpython"]
    package_dir = fixture.REPO / "synthetic" / installed["distribution"]
    rows = []
    for root, prefix, pins in (
        (fixture.REPO, "", expected["vendored"]),
        (package_dir, "installed:", installed["files"]),
    ):
        for name, pin in sorted(pins.items()):
            rows.append(
                {
                    "path": str(root / name),
                    "pinned_as": prefix + name,
                    "expected": pin,
                    "actual": pin,
                    "problem": None,
                    "ok": True,
                }
            )
    return {
        "root": str(fixture.REPO),
        "installed": {
            "checked": True,
            "version": installed["version"],
            "version_ok": True,
            "package_dir": str(package_dir),
        },
        "files": rows,
        "ok": True,
    }


def _lane(tmp_path, data):
    path = tmp_path / "hashes.json"
    path.write_text(json.dumps(data))
    return fixture.sr.build_receipt(
        run_commit="HEAD",
        hashes_report=path,
        science_junit=fixture._designated_junit(tmp_path),
        registry=fixture._registry(tmp_path, []),
    )["lanes"]["live_reference_solver"]


def test_complete_synthetic_report(tmp_path):
    lane = _lane(tmp_path, complete_report())
    assert lane["status"] == fixture.sr.PASS, lane


@pytest.mark.parametrize(
    "defect",
    (
        "false-version-ok",
        "wrong-version",
        "failed-row",
        "wrong-actual",
        "missing-pin",
        "duplicate-pin",
        "substituted-pin",
        "stale-problem",
    ),
)
def test_inconsistent_report_cannot_pass(tmp_path, defect):
    report = complete_report()
    rows = report["files"]
    row = rows[-1]
    assert row["pinned_as"].startswith("installed:")
    if defect == "false-version-ok":
        report["installed"]["version_ok"] = False
    elif defect == "wrong-version":
        report["installed"]["version"] = "0.0.0-unpinned"
    elif defect == "failed-row":
        row["ok"] = False
    elif defect == "wrong-actual":
        row["actual"] = "0" * 64
    elif defect == "missing-pin":
        rows.pop()
    elif defect == "duplicate-pin":
        rows.append(row.copy())
    elif defect == "substituted-pin":
        row.update(actual="0" * 64, expected="0" * 64)
    elif defect == "stale-problem":
        row["problem"] = "MISSING"
    lane = _lane(tmp_path, report)
    assert lane["status"] != fixture.sr.PASS, lane
