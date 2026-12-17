"""Benson & Krause fresh-water saturation. Independent synthetic test vectors.

Source: https://water.usgs.gov/admin/memo/QW/qw11.03.pdf
USGS OWQ Technical Memorandum 2011.03, attachment A2 (1), A4 (7)-(11).
All inputs and polynomial coefficients are exact decimal literals. This
exercise checks mathematical evaluation only. The extra digits have no
experimental meaning. No measurements are read or used.
"""
from fractions import Fraction as Q
import json

from mpmath import mp


TEMPERATURE_C = ("0", "1.15", "11.7", "23.25", "39.9", "40")
PRESSURE_ATM = ("0.5", "0.764", "1.0", "1.062", "1.1")


def _real(q):
    return mp.mpf(q.numerator) / q.denominator


def _row(temp_text, pressure_text):
    t = Q(temp_text)
    kelvin = Q("273.15") + t
    p = Q(pressure_text)

    # Eq 7. Exact common-denominator polynomial for the logarithm.
    log_do = (
        -Q("139.34411") * kelvin**4 + Q("157570.1") * kelvin**3
        - 66423080 * kelvin**2 + 12438000000 * kelvin - 862194900000
    ) / kelvin**4
    # Eq 8 gives 1 at salinity zero. Eqs 10 and 11 use °C and K respectively.
    theta = Q("0.000975") - Q("0.00001426") * t + Q("0.00000006436") * t**2
    log_water = Q("11.8571") - (Q("3840.70") * kelvin + 216961) / kelvin**2

    # Eq 9. Keep the ratio of the virial corrections exact until this point.
    virial = (1 - theta * p) / (1 - theta)
    vapor_atm = mp.exp(_real(log_water))
    do = mp.exp(_real(log_do)) * _real(virial) * (_real(p) - vapor_atm) / (1 - vapor_atm)
    return {"t": temp_text, "P": pressure_text, "mg_L": mp.nstr(do, 65, strip_zeros=False)}


def _grid(digits):
    with mp.workdps(digits):
        return [_row(t, p) for t in TEMPERATURE_C for p in PRESSURE_ATM]


if __name__ == "__main__":
    rows = _grid(100)
    if rows != _grid(160):
        raise ArithmeticError("reference digits did not stabilize across precision settings")
    print(json.dumps(rows, indent=2, ensure_ascii=True, allow_nan=False))
