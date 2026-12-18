"""A local replacement ref must not hide a committed adverse result."""
import json

from experiments.sandbox_foundation.tests import test_xxv_science_status as fixture


def test_local_view_cannot_suppress_failure(tmp_path):
    h = fixture._make_history(tmp_path)
    entry = fixture._entry(h)
    path = entry["evidence"]
    original = (h.repo / path).read_text()
    failed = h.commit("record adverse outcome", {path: json.dumps(dict(json.loads(original), verdict="FAIL"))})
    h.commit("restore reported bytes", {path: original})
    # Local metadata only in the temporary fixture. A client can have
    # replacement objects installed even when its checkout is pristine.
    fixture._g(h.repo, "update-ref", f"refs/replace/{failed}", h.run)
    assert fixture.sr.measured_lane(h.repo / fixture.REG_REL, "HEAD", h.repo)["status"] != fixture.sr.PASS
    assert fixture._lane(h, [entry])["status"] == fixture.sr.INVALID_REGISTRY
    assert json.loads(fixture.sr.git_blob_at(failed, path, h.repo))["verdict"] == "FAIL"
