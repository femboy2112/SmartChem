"""Independent mutation probes from the egress boundary. Temporary Git receipts only."""
import json
from hashlib import sha256
from pathlib import Path

from experiments.sandbox_foundation.tests import test_xxv_science_status as fixture

status = fixture.sr


def test_positive_control(tmp_path):
    history = fixture._make_history(tmp_path)
    assert fixture._lane(history, [fixture._entry(history)])["status"] == status.PASS


def test_corrected_failure_between_identical_reports(tmp_path):
    history = fixture._make_history(tmp_path)
    entry = fixture._entry(history)
    path = entry["evidence"]
    original = (history.repo / path).read_text()
    revised = json.dumps(dict(json.loads(original), verdict="FAIL"))
    failed = history.commit("correct provisional result", {path: revised})
    assert json.loads(status.git_blob_at(failed, path, history.repo))["verdict"] == "FAIL"
    history.commit("restore original bytes without reporting failure", {path: original})
    lane = fixture._lane(history, [entry])
    assert lane["status"] != status.PASS, lane


def test_frozen_weak_tier_cannot_be_stripped(tmp_path):
    history = fixture._make_history(tmp_path, mutate=lambda rules, report: rules.update(tier="W"))
    lane = fixture._lane(history, [fixture._entry(history)])
    assert lane["status"] != status.PASS, lane


def test_negative_uncertainty_cannot_round_to_nonnegative(tmp_path):
    history = fixture._make_history(tmp_path)
    old = fixture._entry(history)
    reg = json.loads((history.repo / fixture.REG_REL).read_bytes())
    pending = dict(reg["entries"][0], id="h3", evidence="ev/third.json", preregistration_path="rules/h3.json")
    transcription = '{"measured":{"synthetic":{"value":1.0,"u_2sigma":-1e-400}}}'
    data_pin = sha256(transcription.encode()).hexdigest()
    rules = json.loads((history.repo / "rules/h1.json").read_bytes())
    rules["holdout_id"] = "h3"
    rules["measured"].update(transcription_path="third.json", transcription_sha256=data_pin)
    frozen = json.dumps(rules)
    pre = history.commit("register third", {fixture.REG_REL: json.dumps({"entries":[old,pending]}),
                           "third.json": transcription, "rules/h3.json": frozen})
    report = json.loads((history.repo / old["evidence"]).read_bytes())
    report.update(holdout_id="h3", preregistration_path="rules/h3.json",
                  preregistration_sha256=sha256(frozen.encode()).hexdigest())
    report["measured"].update(**rules["measured"], u_2sigma=0.0)
    body = json.dumps(report)
    history.commit("report zero uncertainty instead", {"ev/third.json":body})
    third = dict(pending, outcome="PASS", prereg_commit=pre, evidence_sha256=sha256(body.encode()).hexdigest())
    lane = fixture._lane(history, [old,third])
    assert lane["status"] != status.PASS, lane


def test_contradictory_installed_report(tmp_path):
    evidence = Path("docs/research/vitriol/integrity")
    unsigned = json.loads((evidence / "hashes-after.json").read_bytes())
    assert unsigned["ok"] is True and unsigned["installed"]["checked"] is True
    unsigned["installed"]["version_ok"] = False
    unsigned["files"][0]["ok"] = False
    unsigned["files"][0]["actual"] = "0" * 64
    bad = tmp_path / "self-conflicting.json"
    bad.write_text(json.dumps(unsigned))
    outcome = status.build_receipt(
        run_commit="HEAD", hashes_report=bad, science_junit=evidence / "science.xml"
    )["lanes"]["live_reference_solver"]
    assert outcome["status"] != status.PASS, outcome
