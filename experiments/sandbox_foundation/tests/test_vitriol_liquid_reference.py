"""Independent speciation and display checks. Frozen scope in lab/liquid-control.md."""

from copy import deepcopy

import pytest

from experiments.vitriol import core
from experiments.vitriol.liquid_reference import check_samples


@pytest.fixture(scope="module")
def records():
    cases = []
    for demo in core.demos()[:2]:
        spec = demo["spec"]
        cases.append(core.run(spec))
        alternative = deepcopy(spec)
        alternative["model"] = "ideal" if spec["model"] == "davies" else "davies"
        alternative["volumes_L"].update(A=1.25, B=0.75)
        cases.append(core.run(alternative))
    return cases


def test_cell_projection_at_every_stage_and_time(records):
    assert [check_samples(r)["cells"] for r in records] == [34, 34, 44, 44]


def test_mutations_do_not_depend_on_the_record_hash(records):
    for key, value in (("pH_activity", 6.1), ("gamma_monovalent", 1)):
        mutant = deepcopy(records[0])
        mutant["result"]["frames"][0]["derived"]["A"][key] = value
        with pytest.raises(ValueError, match=key):
            check_samples(mutant)
    mutant = deepcopy(records[0])
    f = mutant["result"]["frames"][0]
    for field in ("amounts_mol", "concentrations_mol_L"):
        f[field]["A/Ac-"] += 1e-5
        f[field]["A/HAc"] -= 1e-5
    with pytest.raises(ValueError, match="speciation"):
        check_samples(mutant)
    mutant = deepcopy(records[0])
    mutant["result"]["frames"][0]["concentrations_mol_L"]["A/H+"] *= 10
    with pytest.raises(ValueError, match="conversion"):
        check_samples(mutant)
    mutant = deepcopy(records[2])
    del mutant["result"]["frames"][6]
    with pytest.raises(ValueError, match="frame"):
        check_samples(mutant)
