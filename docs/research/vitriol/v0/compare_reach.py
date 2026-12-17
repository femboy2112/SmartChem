"""Compare raw 'principia_reach_xxvi' output files in the documented order."""
import hashlib
import json
import sys
from pathlib import Path


def compare(paths):
    raw = [p.read_bytes() for p in paths]
    runs = [json.loads(blob) for blob in raw]
    pins = [
        "ac8bdde03893da8522efba04929da3fe29aa62a1",
        "b4209dd4e2e71fa907e9037be2da56263d3ff11c",
        "a3cdb09b9f83c7cf1529879c00e2a466428a2030",
        "a3c1b2f83d8e9ac29df604e4afcb9fa0b3c0054c",
        "ba8a0bb30fe6025c87c815ae866c67a97e42eb36",
    ]
    if [r["revision"] for r in runs] != pins:
        raise ValueError("Expected all five pinned REACH runs in the documented order")
    release, baseline, *others = (run["rows"] for run in runs)
    if len(release) != 28 or any(rows != baseline for rows in others):
        raise ValueError("Incomplete corpus or unexpected divergence from main")
    changes = []
    for original, now in zip(release, baseline, strict=True):
        if original == now:
            continue
        if not original["case"]["masked_bond"] or original["arm"] != "targeted":
            raise ValueError("Unexpected delta outside the targeted masked controls")
        linear = original["request"]["grammar"] == "CAPPED_SCISSION_LINEAR"
        allowed = {"witnesses", "verdict"} | ({"result_digest"} if linear else set())
        if original.keys() != now.keys() or {k for k in original if original[k] != now[k]} != allowed:
            raise ValueError("Unexpected delta to search, candidate identities or admission")
        (a,), (b,) = original["witnesses"], now["witnesses"]
        if a["digest"] != b["digest"] or a["admitted"] or b["admitted"] or a["blocked"] or not b["blocked"]:
            raise ValueError("Unexpected witness change")
        if original["verdict"] != "LIVE" or now["verdict"] != "WITNESS_EMITTED" or b["recognition"] is not None:
            raise ValueError("Missing released defect or missing demotion")
        if linear and (a["ranked_readiness"], b["ranked_readiness"]) != ("REACTION_VOUCHED", "FORMAL_CANDIDATE"):
            raise ValueError("Linear witnesses must demote")
        changes.append({
            "case": original["case"]["label"], "grammar": original["request"]["grammar"],
            "before": a, "after": b, "result_digest_changed": linear,
        })
    if len(changes) != 6 or sum(c["result_digest_changed"] for c in changes) != 3:
        raise ValueError("Expected three linear and three convergent witness changes")
    return {
        "runs": [{"sha": r["revision"], "sha256": hashlib.sha256(blob).hexdigest(), "rows": len(r["rows"])}
                 for r, blob in zip(runs, raw, strict=True)],
        "released_to_main": changes,
        "all_subsequent_rows_equal_main": True,
    }


if __name__ == "__main__":
    print(json.dumps(compare([Path(arg) for arg in sys.argv[1:]]), indent=2, sort_keys=True))
