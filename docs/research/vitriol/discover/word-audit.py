"""Enumerate the directed one-stock path words independently of provider search."""

import hashlib
import json
import platform
import subprocess
from collections import Counter
from pathlib import Path
from statistics import median
from time import perf_counter

from experiments.vitriol import core, discover, discover_plan

# The hand-written table includes only material dependencies.
TABLE = {
    "D": (("acid", "water"), ("lactate", "hydronium")),
    "H": (("hydronium", "bicarbonate"), ("water", "carbonic")),
    "B": (("acid", "bicarbonate"), ("lactate", "carbonic")),
    "A": (("acetic_acid", "water"), ("acetate", "hydronium")),
    "R": (("fumarate", "water"), ("R",)),
    "S": (("fumarate", "water"), ("S",)),
    "r": (("fumarate", "water18"), ("R18",)),
    "s": (("fumarate", "water18"), ("S18",)),
}
EXPECTED = [8, 6, 10, 12, 20, 24, 40, 48]


def selections():
    """Bind all card choices to the table. Keep the original direction."""
    found = {}
    expected = {sides: letter for letter, sides in TABLE.items()}
    for row in discover.catalog()["materials"]:
        answer = discover.run({"schema": discover.SCHEMA, "query": row["name"]})
        for event in answer["result"]["paths"]:
            code = expected[(tuple(event["inputs"]), tuple(event["outputs"]))]
            assert found.setdefault(code, event["id"]) == event["id"]
    assert found.keys() == TABLE.keys() and len(set(found.values())) == len(TABLE)
    return found


def request(word, choices):
    first = TABLE[word[0]][0][0]
    steps = []
    for index, symbol in enumerate(word):
        after = TABLE[symbol][1]
        if index + 1 < len(word):
            next_inputs = TABLE[word[index + 1]][0]
            (chosen,) = set(after).intersection(next_inputs)
        else:
            chosen = after[0]
        steps.append({"path": choices[symbol], "next": chosen})
    return {
        "schema": discover_plan.SCHEMA,
        "start": first,
        "direction": "from",
        "steps": steps,
    }


def evaluate(word):
    """Pay withdrawals from previous outputs first, then borrow any missing copies."""
    loans, stock, shortages = Counter(), Counter(), {}
    frames = [{}]
    for step, symbol in enumerate(word, start=1):
        inputs, outputs = TABLE[symbol]
        for key in inputs:
            if stock[key] == 0:
                loans[key] += 1
                shortages[key] = step
                for old in frames:
                    old[key] = old.get(key, 0) + 1
            else:
                stock[key] -= 1
        stock.update(outputs)
        frames.append(dict(+stock))
    assert loans == frames[0]
    return frames, shortages


def audit():
    choices = selections()
    rows, times, words = {}, [], list(TABLE)
    for n in EXPECTED:
        assert len(words) == n
        for word in words:
            experiment = request(word, choices)
            start = perf_counter()
            record = discover_plan.run(experiment)
            times.append(perf_counter() - start)
            data = record["result"]
            frames, shortages = evaluate(word)
            assert [p["id"] for p in data["paths"]] == [choices[x] for x in word]
            assert data["required"] == frames[0] and data["final"] == frames[-1]
            assert data["frames"] == frames and data["shortage_step"] == shortages
            rows[word] = {
                "record": record["verification"]["record_sha256"],
                "bytes": len(core.encode(record)),
                "shortage_step": shortages,
            }
        words = [
            s + letter
            for s in words
            for letter in TABLE
            if set(TABLE[s[-1]][1]) & set(TABLE[letter][0])
        ]
    return {
        "head": subprocess.check_output(
            ["git", "rev-parse", "HEAD"], text=True
        ).strip(),
        "python": platform.python_version(),
        "script_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        "path_ids": choices,
        "word_counts": EXPECTED,
        "checked": len(rows),
        "seconds": {"median": median(times), "max": max(times), "sum": sum(times)},
        "words": rows,
    }


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("audit requires Python assertions")
    print(json.dumps(audit(), indent=2, sort_keys=True))
