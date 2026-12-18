"""Recompute both live XXIII-S4 pH residuals with decimal arithmetic."""

import json
from decimal import Decimal, localcontext
from pathlib import Path


def check(file):
    report = json.loads(file.read_bytes(), parse_float=Decimal)
    if report["schema"] != "solid-equilibrium-xxiii/3" or report["T_K"] != Decimal("298.15"):
        raise ValueError("wrong schema or temperature")
    with localcontext() as context:
        context.prec = 50
        ref = report["phreeqc"]["pH"]
        for solver, diagnostic in (
            ("kernel_nominal", "agreement_nominal"),
            ("kernel_phreeqc_effective_constants", "agreement_phreeqc_effective"),
        ):
            a_c = Decimal(10) ** -report[solver]["pH_activity"]
            a_m = a_c / Decimal("0.997047")
            residual = -a_m.log10() - ref
            if abs(residual - report[diagnostic]["pH_molal_standard_diff"]) > Decimal("3e-15"):
                raise ValueError("mismatched pH conventions")
            print(solver, residual)
    stress = report["nahcolite_domain_challenge"]
    if stress["guarded_run"]["verdict"] != "OUT_OF_DOMAIN":
        raise ValueError("missing guard refusal")


if __name__ == "__main__":
    check(Path(__file__).with_name("harness.json"))
