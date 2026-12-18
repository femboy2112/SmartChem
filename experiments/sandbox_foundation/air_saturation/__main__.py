"""Equilibrium O₂ in pure water under ordinary water-vapor-saturated air only."""

import argparse
import json

from . import evaluate, verify


def main():
    cli = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    cli.add_argument(
        "--temperature-C",
        dest="temperature",
        nargs=2,
        action="append",
        metavar=("MIN", "MAX"),
        required=True,
    )
    cli.add_argument(
        "--pressure-atm",
        dest="pressure",
        nargs=2,
        action="append",
        metavar=("MIN", "MAX"),
        required=True,
        help="total barometric pressure in atmospheres",
    )
    opts = cli.parse_args()
    if len(opts.temperature) != 1 or len(opts.pressure) != 1:
        cli.error("supply each unit-labelled interval exactly once")
    request = {
        "schema": "air-saturation/1",
        "gas": "ordinary_air_water_vapor_saturated",
        "medium": "pure_water",
        "salinity_ppt": "0",
        "temperature_C": opts.temperature[0],
        "barometric_pressure_atm": opts.pressure[0],
    }
    try:
        result = evaluate(request)
    except ValueError as exc:
        cli.error(str(exc))
    if not verify(request, result):
        cli.error("replay mismatch")
    print(json.dumps(result, sort_keys=True, indent=2))


if __name__ == "__main__":
    main()
