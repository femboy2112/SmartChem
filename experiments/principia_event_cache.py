"""Isolated benchmark for the Principia event-enumeration cache.

Run from the repository root with `python -m experiments.principia_event_cache`.
Each sample runs in a fresh process. Warm runs perform one untimed replay first.
"""
from __future__ import annotations

import argparse
from dataclasses import fields, is_dataclass
from enum import Enum
from hashlib import sha256
import importlib.metadata
import json
import os
from pathlib import Path
import platform
import resource
import subprocess
import sys
import time

from smartchem.experiment.event_search import search_event_routes
from smartchem.experiment.reaction_type_oracle import recognize_reaction_type_outcome
from smartchem.smiles import parse_smiles
from smartchem.verification import VerificationBudget, VerificationContext, VerificationPolicy


CASES = {
    "scission": (
        "CC(=O)Nc1ccc(O)cc1", ("O", "CC(=O)O", "CC(=O)OC(=O)C"), ("Nc1ccc(O)cc1",), {"max_depth": 1},
    ),
    "lateral": ("C1=CCCC=C1", (), ("C=CC=CC=C",), {}),
    "symmetry_null": ("c1ccccc1", (), (), {"lateral_hops": 2}),
    "starved": ("C1=CCCC=C1", (), (), {"lateral_match_budget": 1}),
    "holdout_coproduct": ("O=C1CCCO1", (), ("OCCCC(=O)O",), {}),
    "holdout_cycle": ("C=CC(C)CC=C", (), (), {"lateral_hops": 5, "max_depth": 6}),
    "holdout_convergent_boundary": (
        "CCOC(C)=O", ("O", "CO", "CC(=O)O", "C=C", "CCO", "C=C=O"), (), {"max_depth": 2},
    ),
    "holdout_saturated": (
        "CC(=O)Nc1ccc(O)cc1", ("O", "CC(=O)O", "CC(=O)OC(=O)C"), ("Nc1ccc(O)cc1",),
        {"max_depth": 1, "max_routes": 1},
    ),
}

MODES = ("original-cold", "original-warm", "cached-cold", "cached-warm", "disabled-warm")
FROZEN_COLUMNS = (
    "request_sha256", "ordered_result_sha256", "recognitions_sha256", "canonical_work", "receipt",
    "candidate_route_digests", "recognized_route_digests",
)
FROZEN_REFERENCE = (
    Path(__file__).resolve().parents[1] / "docs/research/principia_chemicae/compression_original.json"
)


def literal(value):
    """Encode the full record, including advisory fields excluded by content digests."""
    if isinstance(value, Enum):
        return [type(value).__name__, value.value]
    if is_dataclass(value):
        return [type(value).__name__, {f.name: literal(getattr(value, f.name)) for f in fields(value)}]
    if isinstance(value, tuple):
        return list(map(literal, value))
    if isinstance(value, frozenset):
        return sorted(map(literal, value), key=encode)
    if value is None or type(value) in (str, int, bool, float):
        return value
    raise TypeError(f"unsupported frozen event record value {type(value).__name__}")


def encode(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False)


def digest(value):
    return sha256(encode(value).encode()).hexdigest()


def sample(case, mode):
    target, reagents, stock, options = CASES[case]
    target_molecule = parse_smiles(target)
    search_args = dict(
        reagents=tuple(map(parse_smiles, reagents)),
        available=tuple(map(parse_smiles, stock)),
        **options,
    )
    cache = None
    if not mode.startswith("original"):
        from smartchem.experiment.event_cache import EventExpansionCache

        cache = EventExpansionCache(enabled=not mode.startswith("disabled"))
        search_args["expansion_cache"] = cache

    def run():
        context = VerificationContext(VerificationPolicy(budget=VerificationBudget.unlimited()))
        with context.activate():
            result = search_event_routes(target_molecule, **search_args)
        return result, context.meter.snapshot()

    if mode.endswith("warm"):
        run()
    before = cache.stats() if cache is not None else None
    start = time.perf_counter()
    result, work = run()
    elapsed = time.perf_counter() - start
    rss = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    after = cache.stats() if cache is not None else None
    start = time.perf_counter()
    recognitions = tuple(
        tuple(recognize_reaction_type_outcome(step) for step in route.steps)
        for route in result.routes
    )
    recognition_elapsed = time.perf_counter() - start
    return {
        "case": case, "mode": mode,
        "elapsed_s": round(elapsed, 6), "process_peak_rss_kib": rss,
        "recognition_elapsed_s": round(recognition_elapsed, 6),
        "request_sha256": digest([list(CASES[case][:3]), options]),
        "ordered_result_sha256": digest(literal(result)),
        "recognitions_sha256": digest(literal(recognitions)),
        "receipt": dict(literal(result.receipt)[1], complete=result.receipt.complete),
        "candidate_route_digests": [route.digest for route in result.routes],
        "recognized_route_digests": [
            route.digest for route, reports in zip(result.routes, recognitions) if all(r.is_match for r in reports)
        ],
        "canonical_work": work.canonical_work,
        "cache": None if after is None else {
            "hits": after.hits - before.hits, "misses": after.misses - before.misses, "entries": after.entries,
            "retained_transforms": after.retained_transforms, "retained_graph_units": after.retained_size,
        },
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--case", action="append", choices=CASES)
    parser.add_argument("--mode", action="append", choices=MODES)
    parser.add_argument("--repeats", type=int, default=3)
    parser.add_argument("--convergent-repeats", type=int, default=1)
    parser.add_argument("--sample", nargs=2, metavar=("CASE", "MODE"))
    args = parser.parse_args()
    if args.sample:
        print(encode(sample(*args.sample)))
        return
    if min(args.repeats, args.convergent_repeats) < 1:
        parser.error("repeat counts must be positive")

    path = "experiments.principia_event_cache"
    reference = json.loads(FROZEN_REFERENCE.read_text())["cases"]
    samples = []
    for case in args.case or CASES:
        repeats = args.convergent_repeats if case == "holdout_convergent_boundary" else args.repeats
        for _ in range(repeats):
            for mode in args.mode or MODES:
                worker = subprocess.run(
                    [sys.executable, "-m", path, "--sample", case, mode],
                    env={**os.environ, "OPENBLAS_NUM_THREADS": "1", "OMP_NUM_THREADS": "1", "PYTHONHASHSEED": "0"},
                    capture_output=True, check=True, text=True, timeout=90,
                )
                sample_row = json.loads(worker.stdout)
                for column in FROZEN_COLUMNS:
                    value = sample_row.pop(column)
                    if value != reference[case][column]:
                        raise ValueError(f"frozen {column} drift for {case}, {mode}: {value!r}")
                samples.append(sample_row)
    print(json.dumps({
        "python": sys.version.split()[0], "platform": platform.platform(), "machine": platform.machine(),
        "numpy": importlib.metadata.version("numpy"), "scipy": importlib.metadata.version("scipy"),
        "original_fixture_sha256": sha256(FROZEN_REFERENCE.read_bytes()).hexdigest(),
        "search_source_sha256": sha256(Path(sys.modules[search_event_routes.__module__].__file__).read_bytes()).hexdigest(),
        "samples": samples,
    }, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
