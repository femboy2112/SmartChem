"""Finite, dimensionless algebra controls. No physical constants or measurement rows."""

from fractions import Fraction as F
from itertools import product


def coefficient_form(x, h, g1, g2, kc, k2, beta, kw):
    a = 2 / g2 + h / (k2 * g1)
    b = (kw / h - h - beta * kc * h / k2) / g1
    return a * x * x + b * x - 2 * kc / g2


def charge(x, h, g1, g2, kc, k2, beta, kw, spectator=0):
    calcium = kc / x
    bicarbonate = h * x / k2
    pair = beta * calcium * bicarbonate
    positive = 2 * calcium / g2 + h / g1 + pair / g1
    negative = 2 * x / g2 + bicarbonate / g1 + kw / h / g1
    return positive - negative + spectator


def main():
    n = 0
    for values in product((F(1, 3), F(2, 3), F(1)), repeat=8):
        if coefficient_form(*values) != -values[0] * charge(*values):
            raise ValueError("elimination identity failed")
        n += 1
    fixture = tuple(map(F, (2, 1, 1, 1, 4, 1, 1, 3)))
    if (
        charge(*fixture)
        or coefficient_form(*fixture)
        or charge(*fixture, spectator=1) != 1
    ):
        raise ValueError("positive or added-charge control failed")
    print(f"{n} exact rational checks, neutral fixture and spectator mutant passed")


if __name__ == "__main__":
    main()
