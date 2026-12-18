"""Pure sucrose and water, at six tabulated equilibrium points.

The model imposes the active temperature after each action. No time,
heat balance, evaporation, reaction or real separation efficiency is
inferred. See docs/research/vitriol/sugar for the table and assumptions.
"""

from __future__ import annotations

from dataclasses import dataclass, replace
from pathlib import Path

from . import core, world

SCHEMA = "vitriol-sugar/1"
MAX_STEPS = 24
_DOCUMENT = "https://nvlpubs.nist.gov/nistpubs/Legacy/circ/nbscircular440.pdf#page=700"
_PDF_SHA256 = "7b4f9ef6138585e4ad12e516988458f17cbef0624651bec5e2227e6d8f76aca5"
# NBS C440 (1942) p. 676 Table 134, col. 3. Convert g / 100 g water to mg / g.
_MG_PER_G = ((10, 1905), (20, 2039), (30, 2195), (40, 2381), (50, 2604), (60, 2873))


def _source():
    # Bind the shared input decoder and the actual lookup rows along with the code.
    return core._sha(
        core.encode({
            "core.py": core._sha(Path(core.__file__).read_bytes()),
            "world.py": core._sha(Path(world.__file__).read_bytes()),
            "sugar.py": core._sha(Path(__file__).read_bytes()),
            "rows": _MG_PER_G,
        })
    )


_IMPORTED = _source()


def catalog() -> dict:
    """Describe the supported inputs and assumptions without running a history."""
    return {
        "schema": SCHEMA,
        "temperatures_c": [temp for temp, _ in _MG_PER_G],
        "rows": [
            {"temperature_c": temp, "sucrose_mg_per_g_water": k}
            for temp, k in _MG_PER_G
        ],
        "source": "NBS Circular C440 (1942), p. 676, Table 134, Herzfeld",
        "source_url": _DOCUMENT,
        "document_sha256": _PDF_SHA256,
        "description": "Pure sugar and water at equilibrium. Each step settles completely in the model.",
        "scope": "Real crystals can form slowly. Times, heat flow, evaporation and separation losses are unknown.",
        "separation": "One vessel gets the liquid and all dissolved sugar. The other gets dry crystals.",
        "recombine": "Combining returns all material to the active vessel at its selected temperature.",
        "max_steps": MAX_STEPS,
        "max_initial_g": 500,
        "max_addition_g": 100,
        "uncertainty": "UNKNOWN",
        "empirical": "UNVERIFIED",
    }


def example() -> dict:
    return {
        "schema": SCHEMA, "water_g": 50, "sugar_g": 120, "temperature_c": 20, "steps": []
    }


def _temperature(value):
    if type(value) is not int or value not in dict(_MG_PER_G):
        raise ValueError("Choose a table temperature of 10, 20, 30, 40, 50 or 60 °C.")
    return value


def _grams(value, *, initial=False):
    if initial:
        if type(value) is not int or not 0 <= value <= 500:
            raise ValueError("Start with 0 to 500 whole grams of each ingredient.")
    elif type(value) is not int or not 1 <= value <= 100:
        raise ValueError("Add 1 to 100 whole grams at a time.")
    return value


def _display_g(mg):
    # Keep whole grams as JSON integers for browser round trips.
    return mg // 1000 if mg % 1000 == 0 else mg / 1000


@dataclass(frozen=True)
class _Vessel:
    water_g: int
    sugar_mg: int
    temperature_c: int

    @property
    def dissolved(self):
        return min(self.sugar_mg, self.water_g * dict(_MG_PER_G)[self.temperature_c])

    def read(self):
        wet = self.dissolved
        dry = self.sugar_mg - wet
        return {
            "temperature_c": self.temperature_c,
            "water_g": self.water_g,
            "dissolved_g": _display_g(wet),
            "crystals_g": _display_g(dry),
            "exact_mg": {"water": self.water_g * 1000, "dissolved": wet, "crystals": dry},
        }


def _step(active, saved, action):
    """Return both vessels and the external additions of water and sugar in mg."""
    if type(action) is not dict or type(action.get("op")) is not str:
        raise ValueError("Choose an action for this step.")
    op = action["op"]
    if op in ("temperature", "water", "sugar"):
        core._fields(action, "op value")
        if op == "temperature":
            temp = _temperature(action["value"])
            if temp == active.temperature_c:
                raise ValueError("This vessel is already at that temperature. Pick a different one.")
            return replace(active, temperature_c=temp), saved, 0, 0
        grams = _grams(action["value"])
        if op == "water":
            return replace(active, water_g=active.water_g + grams), saved, grams * 1000, 0
        return replace(active, sugar_mg=active.sugar_mg + grams * 1000), saved, 0, grams * 1000
    if op == "separate":
        core._fields(action, "op keep")
        if action["keep"] not in ("liquid", "crystals"):
            raise ValueError("Choose whether to work with the liquid or the crystals next.")
        if saved is not None:
            raise ValueError("Both vessels are in use. Recombine them before separating again.")
        if not active.water_g:
            raise ValueError("There is no liquid to separate. Try adding water.")
        if active.sugar_mg == active.dissolved:
            raise ValueError("No crystals to separate. Try cooling the liquid or adding sugar.")
        liquid = replace(active, sugar_mg=active.dissolved)
        solid = replace(active, water_g=0, sugar_mg=active.sugar_mg - active.dissolved)
        if action["keep"] == "crystals":
            return solid, liquid, 0, 0
        return liquid, solid, 0, 0
    if op in ("swap", "recombine"):
        core._fields(action, "op")
        if saved is None:
            raise ValueError("There is only one vessel. Separate two phases first.")
        if op == "swap":
            return saved, active, 0, 0
        # Temperature is externally controlled. No adiabatic mixing calculation.
        mixed = _Vessel(
            active.water_g + saved.water_g,
            active.sugar_mg + saved.sugar_mg,
            active.temperature_c,
        )
        return mixed, None, 0, 0
    raise ValueError("This model only handles temperature, water, sugar and the two vessels.")


def _history(s):
    core._fields(s, "schema water_g sugar_g temperature_c steps")
    if s["schema"] != SCHEMA:
        raise ValueError("Expected a sucrose and water experiment.")
    if type(s["steps"]) is not list or len(s["steps"]) > MAX_STEPS:
        raise ValueError("Supply a list of at most 24 actions.")
    water = _grams(s["water_g"], initial=True)
    stock = _grams(s["sugar_g"], initial=True)
    if not water and not stock:
        raise ValueError("Start with some water, sugar or both.")
    active = _Vessel(water, stock * 1000, _temperature(s["temperature_c"]))
    saved = None
    total_water, total_sugar = water * 1000, stock * 1000
    frames = []
    for index in range(len(s["steps"]) + 1):
        added_water = added_sugar = 0
        if index:
            try:
                active, saved, added_water, added_sugar = _step(active, saved, s["steps"][index - 1])
            except ValueError as exc:
                raise ValueError(f"Step {index}. {exc}") from exc
            total_water += added_water
            total_sugar += added_sugar

        frame = {
            "step": index,
            "active": active.read(),
            "saved": saved.read() if saved is not None else None,
            "added_mg": {"water": added_water, "sugar": added_sugar},
            "total_mg": {"water": total_water, "sugar": total_sugar},
        }
        stocks = [b["exact_mg"] for b in (frame["active"], frame["saved"]) if b is not None]
        if (sum(b["water"] for b in stocks) != total_water
                or sum(b["dissolved"] + b["crystals"] for b in stocks) != total_sugar
                or any(min(b.values()) < 0 for b in stocks)):
            raise ValueError("The two vessels do not balance. No result was accepted.")
        frames.append(frame)
    return frames


def run(spec: dict) -> dict:
    """Validate the complete declaration and return an initial frame plus one per action."""
    source = _source()
    if source != _IMPORTED:
        raise ValueError("Sucrose model source changed after import.")
    s = world._snapshot(spec)
    frames = _history(s)
    model = catalog()
    checks = {
        "schema": "vitriol-sugar-receipt/1",
        "spec_sha256": core._sha(core.encode(s)),
        "model_sha256": core._sha(core.encode(model)),
        "source_sha256": source,
        "disposition": "MODELED",
        "parameters": "TABULATED",
        "empirical": model["empirical"],
        "uncertainty": model["uncertainty"],
        "ledger": "Both vessels balance to the starting inventories plus all additions in integer mg.",
    }
    record = {"spec": s, "result": {"frames": frames, "model": model}, "verification": checks}
    checks["record_sha256"] = core._sha(core.encode(record))
    if source != _source():
        raise ValueError("Sucrose model source changed during execution.")
    return record


def replay(record: dict, *, expected_sha256: str | None = None) -> dict:
    """Regenerate from the submitted declaration and compare an optional trusted pin."""
    saved = world._snapshot(record)
    core._fields(saved, "spec result verification")
    fresh = run(saved["spec"])
    if expected_sha256 is not None and (
        type(expected_sha256) is not str or fresh["verification"]["record_sha256"] != expected_sha256
    ):
        raise ValueError("External record pin mismatch.")
    if core.encode(saved) != core.encode(fresh):
        raise ValueError("The saved sucrose experiment differs from its replay.")
    return fresh
