"""Outward oxygen solubility bounds for pure water in equilibrium with ordinary wet air.

USGS OWQ Technical Memorandum 2011.03, attachment A2 and A4. The
endpoints bound the specified correlation, not physical error or kinetics.
See docs/research/vitriol/air for the derivative proof and source limits.
"""

import re
from decimal import (
    ROUND_CEILING,
    ROUND_FLOOR,
    Context,
    Decimal,
    DivisionByZero,
    InvalidOperation,
    Overflow,
)
from fractions import Fraction as F
from hashlib import sha256
from pathlib import Path

_FIXED = {
    "schema": "air-saturation/1",
    "gas": "ordinary_air_water_vapor_saturated",
    "medium": "pure_water",
    "salinity_ppt": "0",
}
_T = "temperature_C"
_P = "barometric_pressure_atm"
_PLACES = 36


def _implementation_digest():
    try:
        return sha256(Path(__file__).read_bytes()).hexdigest()
    except OSError as exc:
        raise ValueError("cannot verify the local oxygen implementation") from exc


# A trusted, clean source import establishes this process's baseline. An
# edit on disk cannot authorize the still-loaded solver under a new digest.
_IMPORTED_SHA256 = _implementation_digest()


def _interval(pair, lower, upper):
    if (
        type(pair) is not list
        or len(pair) != 2
        or any(
            type(x) is not str or not re.fullmatch(r"[0-9]{1,3}(?:\.[0-9]{1,12})?", x)
            for x in pair
        )
    ):
        raise ValueError(
            "expected two nonnegative decimal strings with up to 12 fractional places"
        )
    low, high = map(F, pair)
    if not lower <= low <= high <= upper:
        raise ValueError("unordered or out-of-domain interval")
    return low, high


def _exp_bounds(x):
    """Enclose exp(rational) using directed division and correctly rounded Decimal.exp."""
    a, b = Decimal(x.numerator), Decimal(x.denominator)
    result = []
    for mode in (ROUND_FLOOR, ROUND_CEILING):
        c = Context(
            prec=72,
            rounding=mode,
            Emin=-999,
            Emax=999,
            clamp=0,
            traps=[InvalidOperation, DivisionByZero, Overflow],
        )
        # exp itself is half-even in Python. Step one representable number
        # outward on each side, even when the exponential was exact.
        y = c.exp(c.divide(a, b))
        result.append(F(c.next_minus(y) if mode == ROUND_FLOOR else c.next_plus(y)))
    return result


def _point(t, p):
    k = t + F("273.15")
    # Eq 7, freshwater at one total atmosphere, mg/L. The atmospheric
    # oxygen fraction is already part of this expression.
    z = 1 / k
    exponent = F("-139.34411") + z * (
        F("157570.1") + z * (-66423080 + z * (12438000000 - 862194900000 * z))
    )
    baseline_low, baseline_high = _exp_bounds(exponent)
    theta = F("0.000975") - F("0.00001426") * t + F("0.00000006436") * t * t
    u_low, u_high = _exp_bounds(F("11.8571") - F("3840.70") * z - 216961 * z * z)
    # Eqs. 9–11. The pressure correction's derivative in vapor pressure
    # has the sign of p - 1. Check both end values to handle either sign.
    factors = [
        (p - u) * (1 - theta * p) / ((1 - u) * (1 - theta)) for u in (u_low, u_high)
    ]
    return baseline_low * min(factors), baseline_high * max(factors)


def _outward(x, upper):
    n, remainder = divmod(x.numerator * 10**_PLACES, x.denominator)
    if upper and remainder:
        n += 1
    units, fraction = divmod(n, 10**_PLACES)
    return f"{units}.{fraction:0{_PLACES}d}"


def evaluate(request):
    """Return a portable envelope for one temperature–pressure rectangle."""
    if (
        type(request) is not dict
        or set(request) != set(_FIXED) | {_T, _P}
        or any(type(k) is not str for k in request)
        or any(
            type(request[k]) is not str or request[k] != v for k, v in _FIXED.items()
        )
    ):
        raise ValueError(
            "expected air-saturation/1 with ordinary wet air and zero salinity"
        )
    inputs = dict(request)
    tlo, thi = _interval(inputs[_T], 0, 40)
    plo, phi = _interval(inputs[_P], F("0.5"), F("1.1"))
    # On the stated domain the correlation increases in P and decreases in t.
    low = _point(thi, plo)[0]
    high = _point(tlo, phi)[1]
    if _implementation_digest() != _IMPORTED_SHA256:
        raise ValueError("oxygen implementation changed since import, reload in a fresh process")
    return {
        "schema": "air-saturation-result/1",
        "input": {**_FIXED, _T: list(inputs[_T]), _P: list(inputs[_P])},
        "oxygen_mg_L": [_outward(low, False), _outward(high, True)],
        "source": {
            "url": "https://water.usgs.gov/admin/memo/QW/qw11.03.pdf",
            "coordinate": "Attachment A2 eq. 1 and A4 eqs. 7-11 at S=0",
            "document_sha256": "3e1c50979cbaadbf88bf832e7a3e14e30b883a438f0e6f50082fec01254eec12",
            "implementation_sha256": _IMPORTED_SHA256,
        },
        "disposition": "MODELED",
        "scope": "Input box and arithmetic only. Decimal places are guard digits, not physical precision.",
        "parameter_uncertainty": "UNKNOWN",
        "empirical": "UNVERIFIED",
    }


def _exact(expected, actual):
    if type(expected) is not type(actual):
        return False
    if type(expected) is dict:
        return (
            all(type(k) is str for k in actual)
            and expected.keys() == actual.keys()
            and all(_exact(v, actual[k]) for k, v in expected.items())
        )
    if type(expected) is list:
        return len(expected) == len(actual) and all(
            _exact(x, y) for x, y in zip(expected, actual)
        )
    return expected == actual


def verify(request, record):
    """Recompute from separately supplied input. A digest does not establish authorship."""
    try:
        return _exact(evaluate(request), record)
    except (ValueError, TypeError):
        return False
