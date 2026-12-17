#!/usr/bin/env python3
"""Synthetic interoperability controls; no SmartChem or chemical validation.

Run: python docs/research/principia_chemicae/probe_succ.py /path/to/SUCC
Requires the original, pinned SUCC source files; no SUCC code is vendored here.
"""
import argparse
from dataclasses import replace
from fractions import Fraction
from hashlib import sha1
import importlib.util
import json
from pathlib import Path
import sys

DONORS = {
    "future_safe_quotient": "2c5f23e0ab53834bf3fbb25074a1affb2c3663bf",
    "lawful_history_gluing": "ee5bd77f1126faff1a2904d8b4418583670ed0dd",
}


def require(condition, message):
    if not condition:
        raise AssertionError(message)


def load(root, name):
    path = root / "observational_succ" / (name + ".py")
    data = path.read_bytes()
    digest = sha1(b"blob " + str(len(data)).encode() + b"\0" + data).hexdigest()
    require(digest == DONORS[name], f"wrong donor blob: {name} {digest}")
    # Execute exactly the verified source bytes, not an unpinned .pyc.
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    exec(compile(data, str(path), "exec"), module.__dict__)
    return module


def quotient(q):
    s = (
        q.State("R_a", "fixture", "constitution"),
        q.State("R_b", "fixture", "constitution"),
        q.State("S", "fixture", "constitution"),
        q.State("yes", "fixture", "satisfied"),
        q.State("no", "fixture", "blocked"),
    )
    action = "request_R"
    edges = (
        q.Edge("R_a", action, "yes", Fraction(1)),
        q.Edge("R_b", action, "yes", Fraction(1)),
        q.Edge("S", action, "no", Fraction(1)),
    )
    machine = q.Machine(s, (action,), edges)
    cert = q.minimize(machine)
    require(q.verify_certificate(machine, cert), "certificate failed")
    require(cert.blocks == (("R_a", "R_b"), ("S",), ("yes",), ("no",)),
            "unexpected quotient")
    bad = q.audit_representation(machine, ("same", "same", "same", "yes", "no"))
    require(not bad["future_safe"] and not bad["autonomous"], "bad merge accepted")
    require(bad["future_obstruction"].word == (action,), "missing separator")
    good = q.audit_representation(machine, ("R", "R", "S", "yes", "no"))
    require(good["future_safe"] and good["autonomous"], "safe merge rejected")
    forged = q.QuotientCertificate((("R_a", "R_b", "S"), ("yes",), ("no",)), ())
    try:
        q.verify_certificate(machine, forged)
    except q.ForgettingError:
        pass
    else:
        raise AssertionError("forged quotient accepted")
    return {"blocks": cert.blocks, "separator": bad["future_obstruction"].word,
            "safe_merge": True, "forged_merge_refused": True}


def gluing(g):
    raw, r, s, goal = (g.PrivateState("fixture", state, report) for state, report in
                       (("raw", "A"), ("config_R", "B"), ("config_S", "B"),
                        ("target", "C")))
    reports, actions = ("A", "B", "C"), ("step_1", "step_2")
    model = g.SourceGraph((raw, r, s, goal), frozenset({raw}),
                          frozenset({(raw, actions[0], r), (s, actions[1], goal)}))
    local = g.locally_compatible(model, "fixture", reports, actions)
    require(local, "negative case must be locally compatible")
    cut = g.lift_or_cut(model, "fixture", reports, actions)
    require(isinstance(cut, g.CutCertificate) and g.verify_cut(model, cut),
            "negative case lacks valid cut")
    sizes = [len(layer) for layer in cut.layers]
    require(sizes == [1, 1, 0], "unexpected reachability layers")
    positive = replace(model, edges=model.edges | {(r, actions[1], goal)})
    witness = g.lift_or_cut(positive, "fixture", reports, actions)
    require(isinstance(witness, g.PathCertificate) and g.verify_path(positive, witness),
            "positive path rejected")
    require(not g.verify_cut(positive, cut), "stale cut accepted")
    require(not g.verify_path(model, witness), "foreign path accepted")
    return {"locally_compatible": local, "cut_sizes": sizes,
            "positive_witness": [x.name for x in witness.states],
            "cross_model_mutations_refused": True}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("succ_root", type=Path)
    args = parser.parse_args()
    result = {
        "scope": "synthetic finite declared models; not SmartChem integration",
        "donor_git_blobs": DONORS,
        "python": sys.version.split()[0],
        "quotient": quotient(load(args.succ_root, "future_safe_quotient")),
        "gluing": gluing(load(args.succ_root, "lawful_history_gluing")),
        "status": "PASS",
    }
    print(json.dumps(result, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
