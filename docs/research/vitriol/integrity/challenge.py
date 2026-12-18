"""Local hostile controls for #166. Run explicitly with pytest and the pinned solver."""

import math
from pathlib import Path

import phreeqpython  # noqa: F401  # mandatory here, including on hosts without the optional package
import pytest

from experiments.sandbox_foundation.tests import (
    test_xxi_s6_na_pair_ablation as ablation,
)
from experiments.sandbox_foundation.tests import test_xxii_s6_factorial as factorial
from experiments.sandbox_foundation.tests import test_xxiv_pitzer_anomaly as pitzer
from experiments.sandbox_foundation.tests import test_xxv_reference_integrity as pins


def _ablation():
    ablation.test_result_records_both_shas_and_removed_reactions(ablation.H.evaluate())


def _factorial():
    factorial.test_rerun_gives_identical_result_serialization(factorial.H.evaluate())


CASES = [
    (ablation.H, "evaluate", "result_s6_na_pair_ablation.json", _ablation),
    (factorial.H, "evaluate", "result_s6b_factorial.json", _factorial),
    (pitzer.P, "run", "result_pitzer_anomaly_xxiv.json", pitzer.test_live_reproduction_when_phreeqc_is_available),
]


@pytest.mark.parametrize("module,method,filename,check", CASES, ids=["XXI", "XXII", "XXIV"])
def test_changed_live_wire_and_missing_file(module, method, filename, check, monkeypatch, tmp_path):
    original = getattr(module, method)
    check()

    def changed():
        row = original()
        if module is ablation.H:
            row["pressure_atm"] = True  # JSON boolean passes a loose Python comparison to 1.0
        elif module is factorial.H:
            row["factors"]["A"]["name"] = "wrong"  # both evaluations agree on a false label
        else:
            cell = row["cells"]["P2_MacInnes_false"]
            cell["pH_phreeqc"] = math.nextafter(cell["pH_phreeqc"], math.inf)
        return row

    with monkeypatch.context() as m:
        m.setattr(module, method, changed)
        with pytest.raises(AssertionError):
            check()

    # Keep the simulation inputs intact while testing only the committed counterpart.
    result = original()
    with monkeypatch.context() as m:
        m.setattr(module, method, lambda: result)
        m.setattr(module, "HERE", tmp_path)
        with pytest.raises(FileNotFoundError) as error:
            check()
        assert Path(error.value.filename) == tmp_path / filename


def test_pitzer_note_changed_or_missing(tmp_path, monkeypatch):
    note = Path("docs/research/OPERATION_XXIV_SOURCE_GROUNDING.md")
    doc = (pins.verify_hashes.REPO / note).read_bytes()
    copy = tmp_path / note
    copy.parent.mkdir(parents=True)
    monkeypatch.setattr(pins.verify_hashes, "REPO", tmp_path)
    with pytest.raises(FileNotFoundError):
        pins.test_pitzer_source_history_and_common_mode_caveat()
    copy.write_bytes(doc)
    pins.test_pitzer_source_history_and_common_mode_caveat()
    copy.write_bytes(doc.replace(b"Harned-lineage common-mode", b"independent"))
    with pytest.raises(AssertionError):
        pins.test_pitzer_source_history_and_common_mode_caveat()
