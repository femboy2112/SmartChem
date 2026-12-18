"""Read-only residual audit against the five git objects named in the charter."""
from __future__ import annotations

import ast
import json
import subprocess

CHARTER = "68d35dc0f7a13a70a46516d94a8260123aa41f17"
DONOR = "a3cdb09b9f83c7cf1529879c00e2a466428a2030"
CANDIDATES = {
    "187": "f7b264a5ae30d5595d3f9f2f91961368dcb2a54e",
    "188": "196f9bbddc705418de44e55d4f57291b501e47fa",
    "190": "ef00f43e03b213bf1a5f33b248667a45da0a82b7",
}


def git(*args):
    return subprocess.check_output(["git", *args], text=True)


def definitions(commit, file):
    module = ast.parse(git("show", commit + ":" + file))
    return {item.name: ast.dump(item, include_attributes=False) for item in module.body
            if isinstance(item, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef))}


def main():
    rows = {}
    for path in git("diff", "--name-only", CHARTER, DONOR).splitlines():
        if not path.endswith(".py") or path.startswith("docs/"):
            continue
        target = path.replace("smartchem/research/", "experiments/principia/")
        target = target.replace("smartchem/experiment/event_rank.py", "experiments/principia/event_rank.py")
        old = definitions(DONOR, path)
        for number, ref in CANDIDATES.items():
            if git("ls-tree", "--name-only", ref, target):
                new = definitions(ref, target)
                rows[path] = {
                    "candidate": number, "file": target, "top_level": len(old),
                    "absent": sorted(set(old) - set(new)),
                    "changed": sorted(k for k in old.keys() & new.keys() if old[k] != new[k]),
                }
                break
        else:
            rows[path] = {"candidate": None, "top_level": len(old)}
    print(json.dumps({
        "charter": CHARTER, "donor": DONOR, "refs": CANDIDATES, "definitions": rows,
    }, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
