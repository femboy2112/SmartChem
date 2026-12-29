import hashlib
import json
import unittest
from pathlib import Path

from experiments.multiverse_instrument.export import project

ROOT = Path(__file__).resolve().parents[1] / "fixtures"
RAW = ROOT / "thermal-reference.json"
GOLDEN = ROOT / "instrument.json"
PIN = ROOT / "thermal-reference.sha256"


def sha(payload):
    return hashlib.sha256(payload).hexdigest()


class ProjectionTests(unittest.TestCase):
    def setUp(self):
        self.raw = RAW.read_bytes()
        self.pin = PIN.read_text().split()[0]
        self.output = project(self.raw, self.pin)

    def test_reference_bytes_and_projection(self):
        self.assertEqual(sha(self.raw), self.pin)
        self.assertEqual(self.output, json.loads(GOLDEN.read_bytes()))
        self.assertEqual(self.output["evidence"]["uncertainty"], "UNKNOWN")
        self.assertEqual(self.output["evidence"]["empirical"], "UNVERIFIED")

    def test_known_input_and_switch_are_visible(self):
        start, end, switch, sampled = (self.output["frames"][i] for i in (0, 4, 5, 6))
        self.assertEqual(
            start["temperature_K"], [307.15, 297.15, 282.15, 288.15, 300.15, 303.15]
        )
        self.assertEqual(
            self.output["units"],
            {"temperature": "K", "time": "s", "energy": "J", "power": "W"},
        )
        self.assertAlmostEqual(start["readings"]["bath-2-E"]["power_W"], 18.0)
        self.assertIsNone(start["readings"]["bath-2-E"]["transfer_J"])
        self.assertEqual((end["side"], switch["side"]), ("END", "START"))
        self.assertEqual(end["time_s"], switch["time_s"])
        self.assertEqual((end["interval_s"], switch["interval_s"]), (0.25, 0))
        self.assertEqual(end["temperature_K"], switch["temperature_K"])
        self.assertEqual(end["readings"]["face-1-4"]["state"], "VALVE_CLOSED")
        self.assertEqual(end["readings"]["face-1-4"]["transfer_J"], 0)
        self.assertEqual(switch["readings"]["face-1-4"]["state"], "VALVE_OPEN")
        self.assertIsNone(switch["readings"]["face-1-4"]["transfer_J"])
        self.assertEqual(
            switch["readings"]["bath-2-E"],
            {
                "state": "INACTIVE",
                "transfer_J": None,
                "power_W": None,
            },
        )
        self.assertGreater(end["readings"]["bath-2-E"]["transfer_J"], 0)
        self.assertLess(sampled["readings"]["bath-3-W"]["transfer_J"], 0)
        self.assertLess(sampled["readings"]["face-1-4"]["transfer_J"], 0)

    def test_projection_verbatim_numbers_and_identity(self):
        source = json.loads(self.raw)
        for frame, projected in zip(source["result"]["frames"], self.output["frames"]):
            self.assertEqual(frame["temperature_K"], projected["temperature_K"])
            face = next(f for f in frame["faces"] if (f["tail"], f["head"]) == (1, 4))
            reading = projected["readings"]["face-1-4"]
            self.assertEqual(face["power_W"], reading["power_W"])
            if frame["interval_s"] > 0:
                self.assertEqual(face["transfer_J"], reading["transfer_J"])
        for stamp in ("spec_sha256", "source_sha256", "record_sha256", "model_sha256"):
            self.assertEqual(
                self.output["provenance"][stamp], source["verification"][stamp]
            )

    def test_refuses_altered_sign_or_source_with_original_pin(self):
        source = json.loads(self.raw)
        face = next(
            f
            for f in source["result"]["frames"][6]["faces"]
            if (f["tail"], f["head"]) == (1, 4)
        )
        face["transfer_J"] *= -1
        with self.assertRaisesRegex(ValueError, "externally retained"):
            project(json.dumps(source).encode(), self.pin)
        source = json.loads(self.raw)
        source["verification"]["source_sha256"] = "a" * 64
        with self.assertRaisesRegex(ValueError, "externally retained"):
            project(json.dumps(source).encode(), self.pin)

    def test_refuses_unit_and_evidence_changes_even_if_repinned(self):
        mutations = (
            ("units", "energy", "kJ", "units"),
            ("disposition", None, "MEASURED", "classification"),
            ("uncertainty", None, "CERTIFIED", "classification"),
            ("source_sha256", None, "a" * 64, "worker source"),
        )
        for group, field, value, explanation in mutations:
            with self.subTest(group=group):
                obj = json.loads(self.raw)
                if field is None:
                    obj["verification"][group] = value
                else:
                    obj["verification"][group][field] = value
                raw = json.dumps(obj).encode()
                with self.assertRaisesRegex(ValueError, explanation):
                    project(raw, sha(raw))

    def test_refuses_duplicate_fields_and_oversized_input(self):
        duplicate = b'{"spec": {},' + self.raw[1:]
        with self.assertRaisesRegex(ValueError, "duplicate"):
            project(duplicate, sha(duplicate))
        too_large = b" " * (512 * 1024 + 1)
        with self.assertRaisesRegex(ValueError, "bounded"):
            project(too_large, sha(too_large))


if __name__ == "__main__":
    unittest.main()
