"""OPERATION XXV-2 (#166): the science run's JSON receipt, with FOUR SEPARATE lanes.

    production_compat      the hosted 1.x ci.yml run (workflowName == CI_WORKFLOW_NAME) whose headSha IS the run
                           commit, read from a `gh run list --json` dump.  Absent or unreadable dump, another
                           workflow's run, or a head SHA other than the run commit => NOT_EVALUATED (never inferred).
    sandbox_numerical      sandbox_foundation pytest junit, executed >= manifest sandbox_expected_executed.
                           Absent => NOT_EVALUATED.
    live_reference_solver  the designated science junit (manifest.json): every case from a designated file, every
                           designated file executed, unique case names, no skip, executed >= expected_executed, AND a
                           present pinned-bytes report with ok == true and the installed solver checked.  Any gap =>
                           UNVERIFIED, never PASS.
    measured_validation    holdouts/REGISTRY.json.  A qualified entry counts only if VERIFIED with git: prereg_commit is
                           a full 40-hex commit and a STRICT ancestor of the run commit AND of every commit that added
                           its evidence file (preregistration before result); the registry AT prereg_commit already
                           holds the entry's id as a qualified PENDING entry; the evidence file exists at the run
                           commit and hashes to evidence_sha256. The registry must match the run commit too.
                           The result must bind the preregistered pins, controls, ID, tier and outcome. Evidence
                           must agree with its original publication. Before PASS, previous qualified registrations
                           and results on every merged branch must still be accounted for. This is
                           provenance verification only. Source independence, actual execution and the suitability
                           of the rules still require scientific review. A qualified entry of tier "W" is malformed by
                           definition (tier W can never qualify).  ANY malformed or unverifiable qualified entry =>
                           INVALID_REGISTRY (never silently dropped); any verified qualified FAIL => FAIL (a sibling
                           PASS does not outvote it); PASS only for a verified qualified PASS; otherwise UNVERIFIED.

A PASS in one lane implies NOTHING about another; the receipt has no overall verdict.  Stdlib only.

    python -m experiments.sandbox_foundation.science.status_record --run-commit SHA --out receipt.json \
        [--science-junit J] [--sandbox-junit J] [--production-runs RUNS.json --production-head-sha SHA] \
        [--hashes-report R.json] [--manifest M] [--registry R]
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import platform
import re
import subprocess
import sys
from decimal import Decimal, InvalidOperation
from pathlib import Path, PurePosixPath, PureWindowsPath

from experiments.sandbox_foundation.science.check_junit import JunitError, junit_summary, violations

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
MANIFEST = HERE / "manifest.json"
REGISTRY = HERE.parent / "holdouts" / "REGISTRY.json"

PASS, FAIL, UNVERIFIED, NOT_EVALUATED, PENDING = "PASS", "FAIL", "UNVERIFIED", "NOT_EVALUATED", "PENDING"
INVALID_REGISTRY = "INVALID_REGISTRY"
#: registry tier that can never qualify (OPERATION XXV preregistration section 8)
TIER_WEAK = "W"
LANES = ("production_compat", "sandbox_numerical", "live_reference_solver", "measured_validation")
#: the top-level ``name:`` of .github/workflows/ci.yml (pinned by test_xxv_science_status.py)
CI_WORKFLOW_NAME = "CI"
_SHA1_40 = re.compile(r"[0-9a-f]{40}")
_SHA256_64 = re.compile(r"[0-9a-f]{64}")


def _counts(s: dict) -> dict:
    return {k: s[k] for k in ("tests", "executed", "passed", "failures", "errors", "skipped")}


def junit_lane(path, expected_executed: int = 1, designated=None) -> dict:
    """PASS only for a readable junit with no failure, no error, NO SKIP, unique case names, executed >=
    expected_executed and (when ``designated`` is given) every case from -- and every file in -- the designated list."""
    if path is None:
        return {"status": NOT_EVALUATED, "reason": "NO_JUNIT_SUPPLIED"}
    try:
        s = junit_summary(path)
    except JunitError as exc:
        return {"status": NOT_EVALUATED, "reason": f"JUNIT_UNREADABLE: {exc}"}
    out = {"counts": _counts(s), "expected_executed": expected_executed, "skipped_cases": s["skipped_cases"],
           "failed_cases": s["failed_cases"], "duplicate_cases": s["duplicate_cases"][:20], "junit": str(path)}
    if s["failures"] or s["errors"]:
        return dict(out, status=FAIL, reason="TEST_FAILURES")
    try:
        v = violations(s, expected_executed, designated)
    except JunitError as exc:
        return dict(out, status=UNVERIFIED, reason=f"DESIGNATED_LIST_UNUSABLE: {exc}")
    if v:
        return dict(out, status=UNVERIFIED, reason="; ".join(v))
    return dict(out, status=PASS, reason="ALL_EXECUTED_NO_SKIP")


def production_lane(runs_path, head_sha, run_commit) -> dict:
    """From `gh run list --workflow ci.yml --json databaseId,headSha,status,conclusion,workflowName,url`.  Only a run
    of the ci.yml workflow (by workflowName) whose headSha is the run commit itself is considered."""
    if runs_path is None or not head_sha:
        return {"status": NOT_EVALUATED, "reason": "NO_PRODUCTION_RUN_DATA_SUPPLIED"}
    if not (isinstance(run_commit, str) and _SHA1_40.fullmatch(run_commit)) or head_sha != run_commit:
        return {"status": NOT_EVALUATED, "head_sha": head_sha, "run_commit": run_commit,
                "reason": "PRODUCTION_HEAD_SHA_IS_NOT_THE_RUN_COMMIT (the lanes must describe one commit)"}
    try:
        runs = json.loads(Path(runs_path).read_text())
    except (OSError, ValueError) as exc:
        return {"status": NOT_EVALUATED, "reason": f"PRODUCTION_RUN_DATA_UNREADABLE: {exc}"}
    if not isinstance(runs, list):
        return {"status": NOT_EVALUATED, "reason": "PRODUCTION_RUN_DATA_NOT_A_LIST"}
    mine = [r for r in runs if isinstance(r, dict) and r.get("headSha") == head_sha
            and r.get("workflowName") == CI_WORKFLOW_NAME
            and isinstance(r.get("databaseId"), int) and not isinstance(r.get("databaseId"), bool)]
    if not mine:
        return {"status": NOT_EVALUATED, "reason": f"NO_{CI_WORKFLOW_NAME}_RUN_FOR_HEAD_SHA {head_sha}"}
    r = max(mine, key=lambda x: x["databaseId"])                     # the latest attempt for this SHA
    base = {"head_sha": head_sha, "run_id": r["databaseId"], "run_status": r.get("status"),
            "conclusion": r.get("conclusion"), "url": r.get("url")}
    if r.get("status") != "completed":
        return dict(base, status=PENDING, reason="CI_RUN_NOT_COMPLETED (in progress is not a pass)")
    if r.get("conclusion") == "success":
        return dict(base, status=PASS, reason="CI_RUN_COMPLETED_SUCCESS")
    return dict(base, status=FAIL, reason=f"CI_RUN_CONCLUSION_{r.get('conclusion')}")


def _git(repo, *args, binary: bool = False):
    """Run git read-only; None if git itself could not be run."""
    try:
        return subprocess.run(["git", "--no-replace-objects", *args], cwd=repo, capture_output=True, text=not binary, timeout=60)
    except (OSError, ValueError, subprocess.SubprocessError):
        return None


def git_resolve_commit(rev, repo=REPO):
    """The full 40-hex SHA of the commit ``rev`` names, or None if it does not name a commit."""
    if not isinstance(rev, str) or not rev or rev.startswith("-"):
        return None
    p = _git(repo, "rev-parse", "--verify", "--quiet", f"{rev}^{{commit}}")
    if p is None or p.returncode != 0:
        return None
    out = p.stdout.strip()
    return out if _SHA1_40.fullmatch(out) else None


def git_is_strict_ancestor(commit: str, descendant: str, repo=REPO) -> bool:
    """True iff ``commit`` != ``descendant`` and ``commit`` is reachable from ``descendant`` (both full SHAs)."""
    if commit == descendant:
        return False
    p = _git(repo, "merge-base", "--is-ancestor", commit, descendant)
    return p is not None and p.returncode == 0


def git_blob_at(commit: str, path: str, repo=REPO):
    """The bytes of ``path`` in ``commit``'s tree, or None if absent."""
    p = _git(repo, "cat-file", "blob", f"{commit}:{path}", binary=True)
    return p.stdout if p is not None and p.returncode == 0 else None


def _path_commits(commit, path, changes, repo):
    """Path-limited history across all parents. An unreadable history cannot establish absence."""
    p = _git(repo, "--literal-pathspecs", "log", "--full-history", "-m", "--no-renames",
             f"--diff-filter={changes}", "--format=%H", commit, "--", path)
    if p is None or p.returncode != 0:
        return None
    revisions = {line.strip() for line in p.stdout.splitlines() if line.strip()}
    return sorted(revisions) if all(_SHA1_40.fullmatch(rev) for rev in revisions) else None


def git_adding_commits(commit: str, path: str, repo=REPO):
    """Every commit reachable from ``commit`` that ADDED ``path`` (renames counted as adds, merges diffed against each
    parent), or None if git could not answer."""
    return _path_commits(commit, path, "A", repo)


def _safe_rel_path(path) -> bool:
    if not isinstance(path, str) or not path or "\\" in path or "\0" in path:
        return False
    pp = PurePosixPath(path)
    return not pp.is_absolute() and all(part not in ("", ".", "..") for part in path.split("/"))


def _object(blob: bytes | None) -> dict:
    """Reject ambiguous JSON at all three boundaries (registry, preregistration and receipt)."""
    def unique(items):
        obj = dict(items)
        if len(obj) != len(items):
            raise ValueError("duplicate JSON key")
        return obj

    def nonfinite(token):
        raise ValueError(token)

    def finite_float(token):
        value = float(token)
        # Only admit decimals that survive the reader's float/JSON round trip.
        # Otherwise two different commitments can compare equal, even across zero.
        if not math.isfinite(value) or Decimal(token) != Decimal(str(value)):
            raise ValueError(token)
        return value

    try:
        obj = json.loads(blob.decode("utf-8"), object_pairs_hook=unique, parse_constant=nonfinite,
                         parse_float=finite_float) if blob else None
    except (ValueError, RecursionError, InvalidOperation):
        return {}
    return obj if isinstance(obj, dict) else {}


def _registration(commit, registry_rel, entry, repo):
    if registry_rel is None:
        return None
    entries = _object(git_blob_at(commit, registry_rel, repo)).get("entries")
    if not isinstance(entries, list):
        return None
    matches = [x for x in entries if isinstance(x, dict) and x.get("id") == entry["id"]]
    if len(matches) != 1:
        return None
    pending = matches[0]
    if (pending.get("qualified") is True and pending.get("outcome") == PENDING
            and pending.get("evidence_sha256") is None
            and pending.get("tier") == entry.get("tier") and pending.get("evidence") == entry["evidence"]):
        return pending
    return None


def _receipt_problems(entry, pending, blob, repo, revisions):
    """Use the XXV runner's existing field names. A matching file hash cannot confer a different verdict."""
    path = pending.get("preregistration_path")
    frozen = git_blob_at(entry["prereg_commit"], path, repo) if _safe_rel_path(path) else None
    rules, report = _object(frozen), _object(blob)
    if (not frozen or rules.get("holdout_id") != entry["id"] or report.get("holdout_id") != entry["id"]
            or entry.get("preregistration_path", path) != path or report.get("preregistration_path") != path
            or report.get("preregistration_sha256") != hashlib.sha256(frozen).hexdigest()):
        return ["receipt does not bind the registered holdout ID and frozen preregistration bytes"]
    for field in ("runner_sha256", "model_identity_digest"):
        digest = rules.get(field)
        if not (isinstance(digest, str) and _SHA256_64.fullmatch(digest) and report.get(field) == digest):
            return [f"receipt does not bind preregistered {field}"]
    if report.get("runner_path") != rules.get("runner_path"):
        return ["receipt disagrees with preregistered runner_path"]
    data, measurement = rules.get("measured"), report.get("measured")
    if not isinstance(data, dict) or not isinstance(measurement, dict):
        return ["missing measured source"]
    for key in ("transcription_path", "transcription_sha256", "quantity"):
        if not isinstance(data.get(key), str) or not data[key] or measurement.get(key) != data[key]:
            return [f"receipt disagrees with preregistered {key}"]
    sources = {path: frozen}
    for kind, source, digest in (("transcription", data["transcription_path"], data["transcription_sha256"]),
                                 ("runner", rules.get("runner_path"), rules["runner_sha256"])):
        raw = git_blob_at(entry["prereg_commit"], source, repo) if _safe_rel_path(source) else None
        if not raw or hashlib.sha256(raw).hexdigest() != digest:
            return [f"{kind} bytes do not match the preregistered hash"]
        sources[source] = raw
    # Reconstruct the declared measurement from the frozen XXV transcription, never from the receipt.
    rows = _object(sources[data["transcription_path"]]).get("measured")
    row = rows.get(data["quantity"]) if isinstance(rows, dict) else None
    for key in ("value", "u_2sigma"):
        value = row.get(key) if isinstance(row, dict) else None
        if (type(value) not in (int, float) or (key == "u_2sigma" and value < 0)
                or type(measurement.get(key)) is not type(value) or measurement[key] != value):
            return [f"missing or inconsistent measured {key}"]
    for rev in revisions:
        if git_blob_at(rev, entry["evidence"], repo) != blob:
            return [f"published evidence changed since {rev}"]
        for source, raw in sources.items():
            if git_blob_at(rev, source, repo) != raw:
                return [f"{source} disagrees with preregistration at evidence publication {rev}"]
    rule = rules.get("verdict_rule")
    if (not isinstance(rule, dict) or not rule or
            json.dumps(rule, sort_keys=True) != json.dumps(report.get("verdict_rule"), sort_keys=True)):
        return ["receipt disagrees with preregistered verdict rule"]
    if (rules.get("tier") != entry.get("tier") or report.get("tier") != entry.get("tier")
            or report.get("verdict") != entry["outcome"]):
        return ["receipt tier or verdict disagrees with registry"]
    declared, observed = rules.get("controls"), report.get("controls")
    if (report.get("controls_all_as_expected") is not True or not isinstance(declared, list) or not declared
            or not isinstance(observed, list) or len(observed) != len(declared)):
        return ["missing or failed preregistered controls"]
    seen = set()
    for control, result in zip(declared, observed):
        if not isinstance(control, dict) or not isinstance(result, dict):
            return ["malformed control"]
        name, expected = control.get("name"), control.get("expected")
        if (not all(isinstance(v, str) and v.strip() for v in (name, control.get("kind"), expected))
                or name in seen
                or result.get("name") != name or result.get("expected") != expected
                or result.get("kind") != control.get("kind")
                or result.get("outcome") != expected or result.get("as_expected") is not True):
            return ["receipt control disagrees with preregistration"]
        seen.add(name)
    return []


def verify_holdout_entry(e: dict, run_full: str, repo=REPO, registry_rel=None) -> list:
    """Every reason a QUALIFIED registry entry cannot be verified at ``run_full`` (empty list = verified).
    ``registry_rel``: the registry's repo-relative path, used to confirm the entry was PENDING at prereg_commit."""
    probs = []
    if "tier" in e and (not isinstance(e["tier"], str) or not e["tier"].strip()):
        probs.append("tier, when present, must be a nonempty string")
    elif "tier" in e and re.match(rf"^{TIER_WEAK}\b", e["tier"].strip().upper()):
        probs.append("tier W (weak, nuisance-limited) can never qualify: it cannot by itself satisfy the 2.0-alpha "
                     "gate whatever its outcome")
    if not (isinstance(e.get("id"), str) and e["id"].strip()):
        probs.append("id must be a non-empty string")
    if e.get("outcome") not in ("PASS", "FAIL", "PENDING"):
        probs.append(f"outcome {e.get('outcome')!r} is not PASS | FAIL | PENDING")
    pre, ev, ev_sha = e.get("prereg_commit"), e.get("evidence"), e.get("evidence_sha256")
    if not _safe_rel_path(ev):
        probs.append(f"evidence {ev!r} is not a repo-relative path")
    if e.get("outcome") == PENDING:
        # At registration the containing commit SHA and result hash cannot be known.
        if ev_sha is not None or (not probs and git_blob_at(run_full, ev, repo) is not None):
            probs.append("a PENDING entry cannot already carry evidence")
        return probs
    if not (isinstance(pre, str) and _SHA1_40.fullmatch(pre)):
        probs.append(f"prereg_commit {pre!r} is not a full 40-hex lowercase SHA")
    if not (isinstance(ev_sha, str) and _SHA256_64.fullmatch(ev_sha)):
        probs.append(f"evidence_sha256 {ev_sha!r} is not a 64-hex lowercase sha256")
    if probs:
        return probs
    shallow = _git(repo, "rev-parse", "--is-shallow-repository")
    if shallow is None or shallow.returncode != 0 or shallow.stdout.strip() != "false":
        return ["complete history is required to check evidence additions"]
    if git_resolve_commit(pre, repo) != pre:
        return [f"prereg_commit {pre} does not resolve to a commit"]
    if not git_is_strict_ancestor(pre, run_full, repo):
        probs.append(f"prereg_commit {pre} is not a strict ancestor of the run commit {run_full}")
    pending = _registration(pre, registry_rel, e, repo)
    if pending is None:
        probs.append(f"the registry at prereg_commit {pre} holds no qualified PENDING entry {e['id']!r} "
                     f"(nothing was preregistered there)")
    blob = git_blob_at(run_full, ev, repo)
    if blob is None:
        probs.append(f"evidence {ev} does not exist at the run commit")
    elif hashlib.sha256(blob).hexdigest() != ev_sha:
        probs.append(f"evidence {ev} at the run commit hashes to {hashlib.sha256(blob).hexdigest()}, "
                     f"not evidence_sha256 {ev_sha}")
    adds = git_adding_commits(run_full, ev, repo)
    if not adds:
        probs.append(f"no commit adding evidence {ev} is visible from the run commit (shallow clone?)")
    else:
        late = [a for a in adds if not git_is_strict_ancestor(pre, a, repo)]
        if late:
            probs.append(f"prereg_commit {pre} is not a strict ancestor of evidence-adding commit(s) {late} "
                         f"(the result was not committed after the preregistration)")
    if not probs:
        # An addition alone cannot attest immutability. A later edit can
        # introduce a FAIL and a second edit erase it without an add.
        revisions = _path_commits(run_full, ev, "AMDT", repo)
        if not revisions or not set(adds).issubset(revisions):
            probs.append("cannot establish complete evidence history")
        else:
            probs.extend(_receipt_problems(e, pending, blob, repo, revisions))
    return probs


def _history_problem(run_full, registry_rel, entries, repo):
    """A current PASS must account for every earlier qualified registration and retain settled results.

    Only walk commits changing this registry. A previous FAIL blocks a green result even if a merge
    discarded the entire study. Missing or unreadable history invalidates the claim, not the experiment.
    """
    revisions = _path_commits(run_full, registry_rel, "AMT", repo)
    if not revisions:
        return "registry history unavailable"
    current = {e["id"]: e for e in entries if e["qualified"]}
    for entry in current.values():
        if entry["outcome"] == PENDING and git_adding_commits(run_full, entry["evidence"], repo) != []:
            return f"cannot establish absence of prior evidence for pending holdout {entry['id']!r}"
    for rev in revisions:
        if rev == run_full:
            continue
        previous = _object(git_blob_at(rev, registry_rel, repo)).get("entries")
        if not isinstance(previous, list):
            return f"missing or unreadable registry at {rev}"
        for old in previous:
            if not isinstance(old, dict) or type(old.get("qualified")) is not bool:
                return f"malformed registry entry at {rev}"
            if not old["qualified"]:
                continue
            identifier = old.get("id")
            new = current.get(identifier) if isinstance(identifier, str) else None
            keys = ("tier", "evidence")
            if old.get("outcome") != PENDING:
                keys += ("outcome", "prereg_commit", "evidence_sha256")
            if new is None or any(old.get(k) != new.get(k) for k in keys):
                return f"qualified holdout {identifier!r} from {rev} omitted, demoted or rewritten"
    return None


def measured_lane(registry_path, run_commit, repo=REPO) -> dict:
    try:
        raw = Path(registry_path).read_bytes()
        reg = _object(raw)
    except (OSError, ValueError) as exc:
        return {"status": UNVERIFIED, "reason": f"REGISTRY_UNREADABLE: {exc}"}
    entries = reg.get("entries") if isinstance(reg, dict) else None
    if not isinstance(entries, list):
        return {"status": UNVERIFIED, "reason": "REGISTRY_HAS_NO_ENTRIES_LIST"}
    base = {"registry": str(registry_path), "n_entries": len(entries)}
    if not entries:
        return dict(base, qualified_entries=[], status=UNVERIFIED, reason="REGISTRY_EMPTY")
    run_full = git_resolve_commit(run_commit, repo)
    try:
        registry_rel = Path(registry_path).resolve().relative_to(Path(repo).resolve()).as_posix()
    except ValueError:
        registry_rel = None                             # outside the repository: no preregistration can be shown
    if run_full is None or registry_rel is None or git_blob_at(run_full, registry_rel, repo) != raw:
        return dict(base, run_commit_resolved=run_full, status=INVALID_REGISTRY,
                    reason="REGISTRY_NOT_BOUND_TO_RUN_COMMIT")
    base["registry_sha256"] = hashlib.sha256(raw).hexdigest()
    considered, invalid, seen = [], [], set()
    for i, e in enumerate(entries):
        if not isinstance(e, dict) or type(e.get("qualified")) is not bool:
            invalid.append({"index": i, "id": e.get("id") if isinstance(e, dict) else None,
                            "problems": ["entry is not an object with a JSON-boolean 'qualified'"]})
            continue
        identifier = e.get("id")
        if not isinstance(identifier, str) or not identifier.strip() or identifier in seen:
            invalid.append({"index": i, "problems": ["missing or duplicate registry id"]})
            continue
        seen.add(identifier)
        if e["qualified"] is not True:
            continue
        probs = verify_holdout_entry(e, run_full, repo, registry_rel)
        row = {"index": i, "id": e.get("id"), "outcome": e.get("outcome"), "prereg_commit": e.get("prereg_commit"),
               "evidence": e.get("evidence"), "verified": not probs and e["outcome"] != PENDING, "problems": probs}
        considered.append(row)
        if probs:
            invalid.append(row)
    base.update(run_commit_resolved=run_full, qualified_entries=considered)
    if invalid:
        return dict(base, status=INVALID_REGISTRY, invalid_entries=invalid,
                    reason="MALFORMED_OR_UNVERIFIABLE_QUALIFIED_ENTRY (fail closed; never dropped)")
    if any(c["outcome"] == "FAIL" for c in considered):
        return dict(base, status=FAIL, reason="QUALIFIED_HOLDOUT_FAILED")
    if any(c["outcome"] == "PASS" for c in considered):
        issue = _history_problem(run_full, registry_rel, entries, repo)
        if issue:
            return dict(base, status=INVALID_REGISTRY, reason=f"REGISTRY_HISTORY_INVALID: {issue}")
        return dict(base, status=PASS, reason="QUALIFIED_PREREGISTERED_HOLDOUT_PASSED")
    return dict(base, status=UNVERIFIED, reason="NO_QUALIFIED_PREREGISTERED_PASS")


def _environment() -> dict:
    import importlib.metadata as md
    vers = {}
    for dist in ("phreeqpython", "periodictable", "pyparsing", "numpy", "scipy", "pytest"):
        try:
            vers[dist] = md.version(dist)
        except md.PackageNotFoundError:
            vers[dist] = None
    return {"python": sys.version, "implementation": platform.python_implementation(),
            "platform": platform.platform(), "distributions": vers}


def _report_directory(value):
    """Check paths lexically. Archived reports can come from other hosts."""
    if type(value) is not str or "\0" in value:
        return None
    path = PurePosixPath(value) if value.startswith("/") else PureWindowsPath(value)
    return path if path.is_absolute() and str(path) == value and ".." not in path.parts else None


def _pinned_bytes_problem(hashes):
    """Validate the full verify_hashes report against this checkout's pins.

    The report can establish internal consistency only. Never read any path
    supplied in it or substitute a digest supplied by the report for a pin.
    """
    if hashes is None:
        return "PINNED_BYTES_REPORT_ABSENT"
    if type(hashes) is not dict or hashes.get("ok") is not True:
        return "PINNED_BYTES_NOT_VERIFIED"
    inst = hashes.get("installed")
    if type(inst) is not dict or inst.get("checked") is not True:
        return "PINNED_BYTES_INSTALLED_SOLVER_NOT_CHECKED"
    if (set(hashes) != {"root", "installed", "files", "ok"}
            or set(inst) != {"checked", "package_dir", "version", "version_ok"}
            or inst["version_ok"] is not True or type(hashes["files"]) is not list):
        return "PINNED_BYTES_REPORT_INCONSISTENT"
    try:
        expected = _object((HERE / "expected_hashes.json").read_bytes())
    except OSError:
        return "PINNED_BYTES_EXPECTATIONS_UNAVAILABLE"
    installed = expected.get("installed_phreeqpython")
    if (expected.get("schema") != "smartchem-science-hashes/1" or type(installed) is not dict
            or installed.get("distribution") != "phreeqpython"
            or type(installed.get("version")) is not str or not installed["version"]
            or inst["version"] != installed["version"]):
        return "PINNED_BYTES_SOLVER_VERSION_UNVERIFIED"
    root = _report_directory(hashes["root"])
    package = _report_directory(inst["package_dir"])
    if not root or not package or package.name != installed["distribution"]:
        return "PINNED_BYTES_SCOPE_MISMATCH"
    required = {}
    for prefix, base, pins in (("", root, expected.get("vendored")),
                               ("installed:", package, installed.get("files"))):
        if type(pins) is not dict or not pins:
            return "PINNED_BYTES_EMPTY_SCOPE"
        for rel, digest in pins.items():
            if (not _safe_rel_path(rel) or ":" in rel or type(digest) is not str
                    or not _SHA256_64.fullmatch(digest)):
                return "PINNED_BYTES_INVALID_EXPECTATION"
            required[prefix + rel] = (str(base / rel), digest)
    for row in hashes["files"]:
        if (type(row) is not dict or set(row) != {"pinned_as", "path", "expected", "actual", "ok", "problem"}
                or type(row["pinned_as"]) is not str or row["ok"] is not True or row["problem"] is not None):
            return "PINNED_BYTES_INVALID_ROW"
        target = required.pop(row["pinned_as"], None)
        if (target is None or row["path"] != target[0]
                or row["expected"] != target[1] or row["actual"] != target[1]):
            return "PINNED_BYTES_ROW_MISMATCH"
    return "PINNED_BYTES_INCOMPLETE" if required else None


def _live_lane(science_junit, manifest, hashes):
    """An alternate manifest may raise the floor but cannot change the designated scope."""
    authority = _object(MANIFEST.read_bytes())
    tests, floor = manifest.get("tests"), manifest.get("expected_executed")
    selected, minimum = authority.get("tests"), authority.get("expected_executed")
    if (manifest.get("schema") != "smartchem-science-manifest/1" or authority.get("schema") != manifest["schema"]
            or type(floor) is not int or type(minimum) is not int or not floor >= minimum > 0
            or type(tests) is not list or not tests or type(selected) is not list
            or not all(_safe_rel_path(t) for t in tests + selected)
            or len(set(tests)) != len(tests) or sorted(tests) != sorted(selected)):
        return {"status": UNVERIFIED, "reason": "LIVE_MANIFEST_SCOPE_MISMATCH"}
    lane = junit_lane(science_junit, floor, tests)
    if lane["status"] == PASS:
        problem = _pinned_bytes_problem(hashes)
        if problem:
            return dict(lane, status=UNVERIFIED, reason=problem)
    return lane


def build_receipt(*, run_commit, science_junit=None, sandbox_junit=None, production_runs=None,
                  production_head_sha=None, hashes_report=None, manifest=MANIFEST, registry=REGISTRY,
                  repo=REPO) -> dict:
    manifest_bytes = Path(manifest).read_bytes()
    man = json.loads(manifest_bytes)
    hashes = None
    if hashes_report is not None:
        try:
            hashes = _object(Path(hashes_report).read_bytes())
            if not hashes:
                raise ValueError("expected an unambiguous nonempty JSON report")
        except (OSError, ValueError) as exc:
            hashes = {"ok": False, "problem": f"HASH_REPORT_UNREADABLE: {exc}"}
    lanes = {
        "production_compat": production_lane(production_runs, production_head_sha, run_commit),
        "sandbox_numerical": junit_lane(sandbox_junit, int(man["sandbox_expected_executed"])),
        "live_reference_solver": _live_lane(science_junit, _object(manifest_bytes), hashes),
        "measured_validation": measured_lane(registry, run_commit, repo),
    }
    return {
        "schema": "smartchem-science-receipt/1",
        "run_commit": run_commit,
        "production_head_sha": production_head_sha,
        "github": {k: os.environ.get(k) for k in ("GITHUB_REPOSITORY", "GITHUB_RUN_ID", "GITHUB_RUN_ATTEMPT",
                                                  "GITHUB_EVENT_NAME", "GITHUB_REF", "GITHUB_SHA")},
        "environment": _environment(),
        "pinned_bytes": hashes,
        "science_tests": man.get("tests", []),
        "lanes": lanes,
        "non_implication": "Lanes are independent. production/sandbox/live-reference PASS never implies "
                           "measured_validation; live-reference agreement is MODEL-vs-MODEL, not measurement.",
    }


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--run-commit", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--science-junit")
    ap.add_argument("--sandbox-junit")
    ap.add_argument("--production-runs")
    ap.add_argument("--production-head-sha")
    ap.add_argument("--hashes-report")
    ap.add_argument("--manifest", default=str(MANIFEST))
    ap.add_argument("--registry", default=str(REGISTRY))
    a = ap.parse_args(argv)

    def _opt(p):                                    # a path that does not exist is "not supplied"
        return p if p and Path(p).is_file() else None

    rec = build_receipt(run_commit=a.run_commit, science_junit=a.science_junit, sandbox_junit=a.sandbox_junit,
                        production_runs=_opt(a.production_runs), production_head_sha=a.production_head_sha,
                        hashes_report=_opt(a.hashes_report), manifest=a.manifest, registry=a.registry)
    Path(a.out).write_text(json.dumps(rec, indent=2, sort_keys=True))
    print(json.dumps({k: v["status"] for k, v in rec["lanes"].items()}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
