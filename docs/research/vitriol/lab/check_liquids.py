"""Run the four predeclared cases and print per-case, per-field maxima."""

import json
from copy import deepcopy

from experiments.vitriol import core
from experiments.vitriol.liquid_reference import check_samples


def controls():
    for demo in core.demos()[:2]:
        spec = demo["spec"]
        variant = deepcopy(spec)
        variant["model"] = "ideal" if spec["model"] == "davies" else "davies"
        variant["volumes_L"].update(A=1.25, B=0.75)
        for case in (spec, variant):
            record = core.run(case)
            yield {
                "scenario": demo["title"],
                "model": case["model"],
                "volumes_L": case["volumes_L"],
                "sha256": record["verification"]["record_sha256"],
                **check_samples(record),
            }


if __name__ == "__main__":
    print(json.dumps(list(controls()), indent=2))
