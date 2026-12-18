"""Check only the frozen synthetic grid, using exact rational Taylor bounds.

From the repository root, run python -m docs.research.vitriol.air.rational_check
in a clean checkout. No field measurements enter this discriminator.
"""
import decimal
import json
import platform
from fractions import Fraction as Q
from hashlib import sha256
from itertools import combinations_with_replacement, product
from pathlib import Path

from experiments.sandbox_foundation import air_saturation as model

T = ("0", "1.15", "11.7", "23.25", "39.9", "40")
P = ("0.5", "0.764", "1.0", "1.062", "1.1")


def _exp(x):
    # For |x|, omitted terms are positive. Subsequent ratios are at most
    # |x|/(k+2). Invert the bracket in reverse order for negative x.
    a = abs(x)
    value = term = Q(1)
    for k in range(1, 161):
        term *= a / k
        value += term
        if a < k + 2:
            tail = term * a / (k + 1) / (1 - a / (k + 2))
            if tail < Q("1e-65"):
                if x < 0:
                    return 1 / (value + tail), 1 / value
                return value, value + tail
    raise ArithmeticError("synthetic reference exhausted its Taylor budget")


def _point(temp, pressure):
    t, p = Q(temp), Q(pressure)
    kelvin = t + Q("273.15")
    lo, hi = _exp(
        -Q("139.34411") + Q("1.575701e5") / kelvin - Q("6.642308e7") / kelvin**2
        + Q("1.243800e10") / kelvin**3 - Q("8.621949e11") / kelvin**4
    )
    water = _exp(Q("11.8571") - Q("3840.70") / kelvin - 216961 / kelvin**2)
    theta = Q("0.000975") - Q("1.426e-5") * t + Q("6.436e-8") * t**2
    virial = (1 - theta * p) / (1 - theta)
    ratios = [(p - u) / (1 - u) for u in water]
    return lo * virial * min(ratios), hi * virial * max(ratios)


def run():
    reference = {(t, p): _point(t, p) for t, p in product(T, P)}
    example_bytes = Path(__file__).with_name("example.json").read_bytes()
    example = json.loads(example_bytes)
    if not model.verify(example["input"], example):
        raise ValueError("example replay failed")
    boxes = 0
    digest = sha256()
    for a, b in combinations_with_replacement(T, 2):
        for c, d in combinations_with_replacement(P, 2):
            request = dict(example["input"], temperature_C=[a, b], barometric_pressure_atm=[c, d])
            with decimal.localcontext() as ctx:
                ctx.prec, ctx.rounding = 1, decimal.ROUND_05UP
                ctx.Emin, ctx.Emax = -1, 1
                for trap in ctx.traps:
                    ctx.traps[trap] = True
                record = model.evaluate(request)
            if not model.verify(request, record):
                raise ValueError(f"cross-context replay failed for {request}")
            lo, hi = map(Q, record["oxygen_mg_L"])
            # Use the derivative signs proved in README.md. Compare with
            # independent rational enclosures of both extremizing corners.
            left = reference[b, c][0] - lo
            right = hi - reference[a, d][1]
            if not 0 <= min(left, right) <= max(left, right) < Q("1e-36"):
                raise ArithmeticError(f"enclosure or excess failed for {request}")
            digest.update(json.dumps(record, sort_keys=True, separators=(",", ":")).encode() + b"\n")
            boxes += 1
    return {
        "scope": "synthetic grid only, exact rational Taylor comparison for the same correlation",
        "temperature_C": T, "barometric_pressure_atm": P,
        "runtime": {"implementation": platform.python_implementation(), "python": platform.python_version(),
                    "decimal": decimal.__version__, "libmpdec": decimal.__libmpdec_version__,
                    "system": platform.system(), "machine": platform.machine()},
        "points": len(reference), "rectangles": boxes,
        "verification": "every enclosure contains both rational corner bounds with <1e-36 mg/L excess per side",
        "replay": "all rectangles matched across Decimal contexts, stored example also matched",
        "source": example["source"],
        "example_sha256": sha256(example_bytes).hexdigest(),
        "checker_sha256": sha256(Path(__file__).read_bytes()).hexdigest(),
        "records_ndjson_sha256": digest.hexdigest(),
    }


if __name__ == "__main__":
    print(json.dumps(run(), indent=2, sort_keys=True))
