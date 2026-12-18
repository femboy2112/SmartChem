"""Inject valid bystander substitutions and attempt clean replay outside the patch."""

from copy import deepcopy
from pathlib import Path
from unittest.mock import patch

from experiments.vitriol import bridge, core, world


def challenge(stage, mode):
    request = bridge.example()
    request["stock"]["amount"] = 4
    admit = world._require
    calls = 0

    def wrong(declaration):
        nonlocal calls
        calls += 1
        if calls != stage:
            return admit(declaration)
        sibling = deepcopy(declaration) if mode == "swap" else declaration
        row = sibling["inventory"][-1]
        assert row["material"] == "bicarbonate" and row["at"] == 11
        row["amount"] /= 2
        return admit(sibling)

    print(stage, mode, end=" ")
    with patch.object(world, "_require", wrong):
        try:
            record = bridge.run(request)
        except ValueError as exc:
            print("refused", exc)
            return

    pin = record["verification"]["record_sha256"]
    print(
        record["decision"],
        "original_request",
        core.encode(record["request"]) == core.encode(request),
        "B11_mol",
        record["world"]["inventory"][-1]["amount"],
        end=" ",
    )
    try:
        bridge.replay(record, expected_sha256=pin)
    except ValueError as exc:
        print("replay refused", exc)
    else:
        print("replay accepted")


if __name__ == "__main__":
    assert Path(world.__file__).resolve().is_relative_to(Path.cwd())
    for i in [1, 2]:
        for fault in ["swap", "mutate"]:
            challenge(i, fault)
