"""A second, decimal calculation on the two exchange demonstrations.

This diagnostic conditions on the reported liquid totals and ionic strength
reconstructed from the sampled molar amounts. It does not verify provenance.
Use on an already replayed record. No numerical solver imports from the lab.
"""

from decimal import Decimal as D
from decimal import localcontext


def _number(value):
    if type(value) not in (float, int):
        raise ValueError("expected numeric field")
    x = D(str(value))
    if not x.is_finite():
        raise ValueError("nonfinite value")
    return x


def _roots(acetate, carbon, sodium, gamma):
    # Same scientific constants as aqueous_equilibrium.py:250-265 and
    # carbonate_equilibrium.py:132-144. Use activity of H+ as the variable.
    ka = D("1.75e-5")
    kw = D("1e-14")
    k1, k2 = D(10) ** D("-6.35"), D(10) ** D("-10.33")

    def species(a):
        # Independent partition through consecutive activity ratios.
        ratio = ka / (a * gamma)
        mono = k1 / (a * gamma)
        di = mono * k2 / (a * gamma**3)
        neutral = carbon / (1 + mono + di)
        acid = acetate / (1 + ratio)
        return {
            "H+": a / gamma,
            "OH-": kw / (a * gamma),
            "HAc": acid,
            "Ac-": acid * ratio,
            "CO2(aq)": neutral,
            "HCO3-": neutral * mono,
            "CO3-2": neutral * di,
            "Na+": sodium,
        }

    def charge(a):
        c = species(a)
        return c["H+"] + sodium - c["OH-"] - c["Ac-"] - c["HCO3-"] - 2 * c["CO3-2"]

    lo, hi = D("1e-20"), D(1)
    if not charge(lo) < 0 < charge(hi):
        raise ValueError("no bracket for the declared totals")
    for _ in range(135):
        mid = (lo + hi) / 2
        if charge(mid) < 0:
            lo = mid
        else:
            hi = mid
    a = (lo + hi) / 2
    return species(a), -a.log10()


def check_samples(record):
    """Check liquid projections on a trusted exchange record, raising on mismatch."""
    spec = record["spec"]
    if (
        spec["world"] != "unified_vinegar_bicarbonate"
        or spec["temperature_K"] != 298.15
        or spec["model"] not in ("ideal", "davies")
    ):
        raise ValueError("outside the mixed liquid reference")
    errors = {}

    def compare(label, measured, predicted, absolute, relative="0"):
        delta = abs(measured - predicted)
        if delta > D(absolute) + D(relative) * abs(predicted):
            raise ValueError(f"{label} mismatch: {delta}")
        errors[label] = max(errors.get(label, D(0)), delta)

    with localcontext() as ctx:
        ctx.prec = 40
        frames = record["result"]["frames"]
        if len(frames) != sum(p["n_steps"] + 1 for p in spec["schedule"]):
            raise ValueError("frame count")
        start, index = D(0), 0
        for phase, part in enumerate(spec["schedule"]):
            duration = _number(part["duration_s"])
            steps = part["n_steps"]
            for i in range(steps + 1):
                f = frames[index]
                if (f["index"], f["phase_index"], f["phase"]) != (
                    index,
                    phase,
                    part["name"],
                ):
                    raise ValueError("frame identity")
                local = duration * i / steps
                compare("time_s", _number(f["time_s"]), start + local, "1e-11")
                compare("phase_time_s", _number(f["phase_time_s"]), local, "1e-11")
                for cell in ("A", "B"):
                    _check_cell(spec, f, cell, compare)
                index += 1
            start += duration
        return {
            "cells": 2 * index,
            "maximum_absolute_differences": {k: float(v) for k, v in errors.items()},
        }


def _check_cell(spec, frame, cell, compare):
    volume = _number(spec["volumes_L"][cell])
    data = frame["derived"][cell]
    charges = {
        "H+": 1,
        "OH-": -1,
        "HAc": 0,
        "Ac-": -1,
        "CO2(aq)": 0,
        "HCO3-": -1,
        "CO3-2": -2,
        "Na+": 1,
    }
    c = {}
    for name in charges:
        key = f"{cell}/{name}"
        c[name] = _number(frame["amounts_mol"][key]) / volume
        compare(
            "conversion_M",
            _number(frame["concentrations_mol_L"][key]),
            c[name],
            "1e-16",
        )

    ionic = sum(z**2 * c[name] for name, z in charges.items()) / 2
    gamma = D(1)
    if spec["model"] == "davies":
        if not 0 <= ionic <= D("0.5"):
            raise ValueError("outside Davies scope")
        gamma = D(10) ** (
            -D("0.509") * (ionic.sqrt() / (1 + ionic.sqrt()) - D("0.3") * ionic)
        )
    expected, ph = _roots(
        c["HAc"] + c["Ac-"], c["CO2(aq)"] + c["HCO3-"] + c["CO3-2"], c["Na+"], gamma
    )
    for name, prediction in expected.items():
        compare("speciation_M", c[name], prediction, "1e-11", "1e-9")
    compare(
        "ionic_strength_M", _number(data["ionic_strength_M"]), ionic, "1e-11", "1e-9"
    )
    compare("gamma_monovalent", _number(data["gamma_monovalent"]), gamma, "1e-9")
    compare("pH_activity", _number(data["pH_activity"]), ph, "1e-8")
    compare(
        "pH_concentration",
        _number(data["pH_concentration"]),
        -expected["H+"].log10(),
        "1e-8",
    )
    compare("pH", _number(data["pH"]), ph, "1e-8")
