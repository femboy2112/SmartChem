"""Run under Python 3.12 from each worktree root, python - < PATH."""
from experiments.vitriol import core
import json
import copy
from pathlib import Path
import subprocess
import os

root = Path(os.environ["RECEIPTS"])
sha = subprocess.check_output(["git","rev-parse","HEAD"],text=True).strip()
demos = [row["spec"] for row in core.demos()]
extra = copy.deepcopy(next(s for s in demos if len(s["initial"])>=3))
extra["initial"][0]["amount_mol"] *= 0.5
for i,s in enumerate([*demos,extra]):
    r=core.run(s)
    v=r["verification"]
    assert core.replay(r,expected_sha256=v["record_sha256"])==r
    (root/(sha+"-"+str(i)+".json")).write_bytes(core.encode(r))
    print(sha,i,v["record_sha256"], v["source_sha256"],len(r["result"]["frames"]))
    for other in sorted(root.glob("*-"+str(i)+".json")):
        if other.name.startswith(sha):
            continue
        old=core.decode(other.read_bytes())
        try:
            core.replay(old,expected_sha256=old["verification"]["record_sha256"])
        except ValueError as err:
            print("old refused",other.name[:7],err)
        else:
            raise AssertionError("accepted foreign record")
