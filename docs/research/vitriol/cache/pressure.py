"""Untimed capacity probe. Run from checkout with PYTHONPATH=."""
from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
from dataclasses import asdict, replace
from pathlib import Path


def exercises():
    from smartchem.experiment.event_cache import EventExpansionCache

    from experiments.principia_event_control import _contract, _inputs
    from smartchem.experiment.event_search import search_event_routes
    from smartchem.verification import (
        VerificationBudget,
        VerificationContext,
        VerificationPolicy,
    )

    cache = EventExpansionCache()
    ring, opts = _inputs("ring")

    def search(molecule, args):
        def execute(kwargs):
            ctx = VerificationContext(VerificationPolicy(budget=VerificationBudget.unlimited()))
            with ctx.activate():
                result = search_event_routes(molecule, **kwargs)
            return _contract(result, ctx.meter.snapshot())

        direct = execute(args)
        replay = execute({**args, "expansion_cache": cache})
        if replay != direct:
            raise ValueError("capacity pressure changed the search contract")
        return {"sha256": direct["literal"], "canonical_work": direct["canonical_work"],
                "stats": asdict(cache.stats())}

    rows = []
    for cap in (*range(1, 13), 1):
        row = search(ring, {**opts, "lateral_match_budget": cap})
        if row["stats"]["entries"] > 32:
            raise ValueError("entry cap exceeded")
        rows.append({"budget": cap, **row})
    if (rows[-2]["stats"]["entries"] != 32
            or rows[-1]["stats"]["misses"] <= rows[-2]["stats"]["misses"]
            or rows[0]["sha256"] != rows[-1]["sha256"]):
        raise ValueError("eviction discriminator failed")
    cache.clear()
    if any(asdict(cache.stats()).values()):
        raise ValueError("clear left retained state")
    oversized = search(replace(ring, state="x" * 1025),
                       {**opts, "lateral_hops": 0, "max_coproduct_events": 0})
    if any(oversized["stats"].values()):
        raise ValueError("oversized key admitted")
    return {"ordered": rows, "after_clear_and_oversized": oversized}


def run():
    from experiments.principia_event_control import (
        DELTA,
        DIRECT,
        DONOR,
        _export,
        _source,
    )

    with tempfile.TemporaryDirectory() as tmp:
        source = {**_source(DIRECT, ("smartchem",)), **_source(DONOR, DELTA)}
        _export(Path(tmp), source)
        env = {**os.environ, "OPENBLAS_NUM_THREADS": "1", "OMP_NUM_THREADS": "1", "MKL_NUM_THREADS": "1"}
        raw = subprocess.check_output(
            [sys.executable, "-I", "-B", str(Path(__file__).resolve()), "--worker"],
            env=env, cwd=tmp, timeout=120,
        )
        return json.loads(raw)


if __name__ == "__main__":
    if sys.argv[1:] == ["--worker"]:
        sys.path[:0] = [str(Path.cwd()), str(Path(__file__).resolve().parents[4])]
        print(json.dumps(exercises(), sort_keys=True))
    else:
        print(json.dumps(run(), indent=2, sort_keys=True))
