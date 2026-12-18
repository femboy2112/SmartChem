"""The live-reference verdict must follow the whole report, including its scope."""

import json
from copy import deepcopy

from experiments.sandbox_foundation.science import status_record as status
from experiments.sandbox_foundation.tests.test_xxv_science_status import (
    _designated_junit,
    _hashes_ok,
    _registry,
)


def _report(tmp_path):
    return json.loads(_hashes_ok(tmp_path).read_bytes())


def _lane(tmp_path, report, *, manifest=status.MANIFEST):
    report_path = tmp_path / "hashes.json"
    report_path.write_text(report if isinstance(report, str) else json.dumps(report))
    return status.build_receipt(run_commit="HEAD", science_junit=_designated_junit(tmp_path),
                                registry=_registry(tmp_path, []),
                                hashes_report=report_path, manifest=manifest)["lanes"]["live_reference_solver"]


def test_full_report_and_reordered_rows(tmp_path):
    report = _report(tmp_path)
    assert _lane(tmp_path, report)["status"] == status.PASS
    report["files"].reverse()
    assert _lane(tmp_path, report)["status"] == status.PASS


def test_contradictory_installed_and_vendored_findings(tmp_path):
    report = _report(tmp_path)
    report["installed"]["version_ok"] = False
    report["files"][0].update(actual="0" * 64, ok=False)
    assert _lane(tmp_path, report)["status"] == status.UNVERIFIED


def test_report_flags_are_strict_and_self_contained(tmp_path):
    for change in ({"ok": 1}, {"error": "unexpected"}, {"root": None}, {"files": []},
                   {"files": [{}]}, {"files": "not a list"}):
        assert _lane(tmp_path, {**_report(tmp_path), **change})["status"] == status.UNVERIFIED
    for change in ({"checked": 1}, {"version_ok": 1}, {"version_ok": False}, {"version": 1.62},
                   {"version": "1.6.1"}, {"package_dir": False}, {"problem": "NOT_INSTALLED"}):
        report = _report(tmp_path)
        report["installed"].update(change)
        assert _lane(tmp_path, report)["status"] == status.UNVERIFIED


def test_matching_forged_values_cannot_replace_a_vendored_pin(tmp_path):
    for change in ({"ok": 1}, {"problem": "MISSING"}, {"actual": "x"}, {"expected": 1},
                   {"expected": "0"*64, "actual": "0"*64}, {"pinned_as": ["path"]}):
        report = _report(tmp_path)
        report["files"][0].update(change)
        assert _lane(tmp_path, report)["status"] == status.UNVERIFIED


def test_same_digest_wrong_path_and_installed_scope(tmp_path):
    report = _report(tmp_path)
    first, same = next((a, b) for i, a in enumerate(report["files"]) for b in report["files"][i+1:]
                       if a["expected"] == b["expected"])
    first["path"] = same["path"]
    assert _lane(tmp_path, report)["status"] == status.UNVERIFIED
    report = _report(tmp_path)
    report["installed"]["package_dir"] += "/other"
    assert _lane(tmp_path, report)["status"] == status.UNVERIFIED


def test_duplicate_nested_json_keys_and_nonfinite_numbers_cannot_pass(tmp_path):
    encoded = json.dumps(_report(tmp_path))
    for value in ("false", "NaN"):
        text = encoded.replace('"version_ok": true', f'"version_ok": {value}, "version_ok": true')
        assert text != encoded and _lane(tmp_path, text)["status"] == status.UNVERIFIED


def test_ambiguous_or_lowered_live_floor_cannot_authorize_a_run(tmp_path):
    good = json.loads(status.MANIFEST.read_bytes())
    path = tmp_path / "manifest.json"
    for floor in (True, 0, 1, str(good["expected_executed"])):
        path.write_text(json.dumps({**good, "expected_executed": floor}))
        assert _lane(tmp_path, _report(tmp_path), manifest=path)["status"] == status.UNVERIFIED
    copy = deepcopy(good)
    copy["tests"].append(copy["tests"][0])
    path.write_text(json.dumps(copy))
    assert _lane(tmp_path, _report(tmp_path), manifest=path)["status"] == status.UNVERIFIED
