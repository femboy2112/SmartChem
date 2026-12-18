"""A shared dispatcher must be pinned by source, without importing its modules."""

from pathlib import Path

import pytest

from experiments.vitriol import ensemble as e


@pytest.mark.parametrize(
    "name", ["instrument.py", "field.py", "world.py", "geometry.py", "field_bound.py"]
)
def test_worker_dispatch_sources_cannot_change_or_disappear(
    tmp_path, monkeypatch, name
):
    # Simulate a checkout with additional dispatch dependencies. Nothing in
    # this directory should ever be imported when taking a commitment.
    for path in Path(e.__file__).parent.glob("*.py"):
        if path.name != name:
            (tmp_path / path.name).write_bytes(path.read_bytes())
    monkeypatch.setattr(e, "__file__", str(tmp_path / "ensemble.py"))
    monkeypatch.setattr(e, "_IMPORTED_FILES", e._worker_files())
    plan = e.compose(e.example()["specs"][0])
    old = e.initial_pin(plan)
    extra = tmp_path / name
    extra.write_text("raise AssertionError('must not import')\n")
    with pytest.raises(ValueError, match="source changed"):
        e.initial_pin(plan)
    monkeypatch.setattr(e, "_IMPORTED_FILES", e._worker_files())
    assert e.initial_pin(plan) != old
    extra.write_text("# changed after import\n")
    with pytest.raises(ValueError, match="source changed"):
        e.initial_pin(plan)
    extra.unlink()
    with pytest.raises(ValueError, match="source changed"):
        e.initial_pin(plan)
