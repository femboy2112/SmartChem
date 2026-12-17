"""Alternative equation evaluation only on the frozen synthetic decimal grid."""
import json
from decimal import Decimal as D, localcontext
from itertools import product
from pathlib import Path

rows = json.loads(Path(__file__).with_name("reference.json").read_bytes())
grid = product(("0", "1.15", "11.7", "23.25", "39.9", "40"), ("0.5", "0.764", "1.0", "1.062", "1.1"))
with localcontext() as context:
    context.prec = 120
    for row, (temp, pressure) in zip(rows, grid, strict=True):
        if (row["t"], row["P"]) != (temp, pressure):
            raise ValueError("wrong synthetic input coordinates")
        t, p = D(temp), D(pressure)
        kelvin = t + D("273.15")
        base = (-D("139.34411") + D("1.575701e5") / kelvin - D("6.642308e7") / kelvin**2
                + D("1.243800e10") / kelvin**3 - D("8.621949e11") / kelvin**4).exp()
        u = (D("11.8571") - D("3840.70") / kelvin - D("216961") / kelvin**2).exp()
        h = D("0.000975") - D("1.426e-5") * t + D("6.436e-8") * t**2
        check = base * (p - u) * (1 - h * p) / ((1 - u) * (1 - h))
        if D(row["mg_L"]) != D(format(check, ".65g")):
            raise ArithmeticError("65-digit reference mismatch")
print(f"Decimal at 120 digits matched {len(rows)} synthetic outputs rounded to 65 significant figures")
