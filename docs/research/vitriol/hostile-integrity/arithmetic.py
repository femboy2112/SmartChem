"""Offline #196 audit of XXII PREREGISTRATION_FACTORIAL.md §§6–7.

Recompute the archive's 17 eight-cell transforms with exact rational operations
on serialized decimals. Before evaluating, set an absolute discrepancy ceiling
of 1e-12 per stored mean, contrast or effect and demand exact pH class agreement.
This roundoff allowance for summary reconstruction does not bound solver error.
"""

import json
from fractions import Fraction as Q
from hashlib import sha256
from pathlib import Path

ARCHIVE = Path(
    "experiments/sandbox_foundation/benchmarks/carbonate_na_pair_s6/result_s6b_factorial.json"
)
GRID = {f"O{i}" for i in range(1, 7)} | {f"C{i}" for i in range(1, 6)}
NAMES = ("---", "A--", "-B-", "AB-", "--C", "A-C", "-BC", "ABC")
EFFECTS = ("A", "B", "AB", "C", "AC", "BC", "ABC")
LIMIT = Q("1e-12")


def audit(data):
    grid = data["carbonate_grid"]
    mixed = data["mixed_holdout"]
    assert grid.keys() == GRID and mixed.keys() == {"dilute", "concentrated"}
    blocks = {**grid, "NIST": data["nist_srm191d"], **mixed}
    errors = {}
    labels = 0
    for name, block in blocks.items():
        assert block["cells"].keys() == set(NAMES)
        for key in ("pH",) if name in GRID else ("pH", "I"):
            y = [Q(block["cells"][cell][key]) for cell in NAMES]
            # Each stage computes marginal sums and present-minus-absent differences.
            # The output index is the bit mask of differenced dimensions.
            for bit in (1, 2, 4):
                for i in range(8):
                    if not i & bit:
                        a, b = y[i], y[i + bit]
                        y[i], y[i + bit] = a + b, b - a
            section = block[f"{key}_factorial"]
            assert (
                section["effects"].keys() == section["contrasts"].keys() == set(EFFECTS)
            )
            errors[f"{name}/{key}/mean"] = abs(y[0] / 8 - section["mean"])
            for factor, contrast in zip(EFFECTS, y[1:], strict=True):
                effect = contrast / 4
                for kind, value in (("effects", effect), ("contrasts", contrast)):
                    errors[f"{name}/{key}/{kind}/{factor}"] = abs(
                        value - section[kind][factor]
                    )
                if key == "pH":
                    category = (
                        "NULL"
                        if abs(effect) < Q("1e-4")
                        else "AMBIGUOUS"
                        if abs(effect) < Q("1e-3")
                        else "MATERIAL"
                    )
                    assert section["effect_classes"][factor] == category
                    labels += 1
    assert len(errors) == 255 and labels == 98
    worst = max(errors, key=errors.get)
    return {
        "scalars": len(errors),
        "pH_classes": labels,
        "maximum_error": str(errors[worst]),
        "at": worst,
        "limit": str(LIMIT),
        "within_limit": errors[worst] <= LIMIT,
    }


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Run with assertions enabled")
    raw = ARCHIVE.read_bytes()
    d = json.loads(raw, parse_float=Q)
    out = audit(d)
    out["sha256"] = sha256(raw).hexdigest()
    d["carbonate_grid"]["O2"]["cells"]["A--"]["pH"] += Q("1e-7")
    out["changed_cell_detected"] = not audit(d)["within_limit"]
    print(json.dumps(out, indent=2))
    assert out["within_limit"] and out["changed_cell_detected"]
