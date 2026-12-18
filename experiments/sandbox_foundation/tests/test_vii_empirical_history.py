"""Independent mutation probes from the egress boundary. Temporary Git receipts only."""

import json
from hashlib import sha256

import pytest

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
    assert (
        json.loads(status.git_blob_at(failed, path, history.repo))["verdict"] == "FAIL"
    )
    history.commit("restore original bytes without reporting failure", {path: original})
    lane = fixture._lane(history, [entry])
    assert lane["status"] != status.PASS, lane


def test_frozen_weak_tier_cannot_be_stripped(tmp_path):
    history = fixture._make_history(
        tmp_path, mutate=lambda rules, report: rules.update(tier="W")
    )
    lane = fixture._lane(history, [fixture._entry(history)])
    assert lane["status"] != status.PASS, lane


@pytest.mark.parametrize(
    ("value", "uncertainty", "matching"),
    [
        ("1.0", "0.0", True),
        ("1.0", "-1e-400", False),
        ("1.000000000000000001", "0.0", False),
    ],
)
def test_transcription_survives_decimal_ingress(tmp_path, value, uncertainty, matching):
    """The report always claims (1.0, 0.0). A binary64 conversion erases both discrepancies."""
    history = fixture._make_history(tmp_path)
    old = fixture._entry(history)
    reg = json.loads((history.repo / fixture.REG_REL).read_bytes())
    pending = dict(
        reg["entries"][0],
        id="h3",
        evidence="ev/third.json",
        preregistration_path="rules/h3.json",
    )
    transcription = (
        f'{{"measured":{{"synthetic":{{"value":{value},"u_2sigma":{uncertainty}}}}}}}'
    )
    data_pin = sha256(transcription.encode()).hexdigest()
    rules = json.loads((history.repo / "rules/h1.json").read_bytes())
    rules["holdout_id"] = "h3"
    rules["measured"].update(
        transcription_path="third.json", transcription_sha256=data_pin
    )
    frozen = json.dumps(rules)
    pre = history.commit(
        "register third",
        {
            fixture.REG_REL: json.dumps({"entries": [old, pending]}),
            "third.json": transcription,
            "rules/h3.json": frozen,
        },
    )
    report = json.loads((history.repo / old["evidence"]).read_bytes())
    report.update(
        holdout_id="h3",
        preregistration_path="rules/h3.json",
        preregistration_sha256=sha256(frozen.encode()).hexdigest(),
    )
    report["measured"].update(**rules["measured"], u_2sigma=0.0)
    body = json.dumps(report)
    history.commit("report zero uncertainty instead", {"ev/third.json": body})
    third = dict(
        pending,
        outcome="PASS",
        prereg_commit=pre,
        evidence_sha256=sha256(body.encode()).hexdigest(),
    )
    lane = fixture._lane(history, [old, third])
    assert (lane["status"] == status.PASS) is matching, lane
