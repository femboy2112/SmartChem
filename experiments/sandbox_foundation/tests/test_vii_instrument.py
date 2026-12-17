"""Independent checks of the closed, locally equilibrated spatial instrument."""

import math
from decimal import Decimal as D, localcontext

import pytest

from experiments.vitriol import core, liquid_reference


def pair(model):
    return dict(
        schema="vitriol-field/1",
        model=model,
        nx=2,
        ny=1,
        cell_volume_L=0.5,
        temperature_K=298.15,
        dt_s=0.25,
        scheme="monolithic",
        initial_mol={"A": [0.005, 0], "B": [0, 0.0025], "S": [0, 0]},
        conductance_L_s={"A": 0.125, "B": 0.125},
        reactive_cells=[],
        forward_s=0,
        reverse_s=0,
        dissolution_s=0,
        walls=[],
        valves=[[0, 1]],
        inlet_mol_s=[0, 0],
        outlet_L_s=[0, 0],
        stages=[{"steps": 2, "open": []}, {"steps": 4, "open": [[0, 1]]}],
    )


@pytest.mark.parametrize("model", ["acetate-ideal", "acetate-davies"])
def test_valve_changes_mass_distribution_and_pH(model):
    from experiments.vitriol import instrument

    record = instrument.run(pair(model))
    frames = record["result"]["frames"]
    assert len(frames) == 8
    assert frames[2]["aqueous"] == frames[3]["aqueous"]
    assert frames[2]["aqueous"] != frames[-1]["aqueous"]
    for f in frames:
        decay = math.exp(-0.5 * max(0, f["time_s"] - 0.5))
        for i, sign in enumerate([1, -1]):
            a = 0.0025 * (1 + sign * decay)
            b = 0.00125 * (1 - sign * decay)
            assert abs(f["amounts_mol"]["A"][i] - a) < 1e-11
            assert abs(f["amounts_mol"]["B"][i] - b) < 1e-11
            check_equilibrium(f, i, model)


def check_equilibrium(f, i, model):
    aq = f["aqueous"]
    c = {k: D(str(v[i])) for k, v in aq["species_mol_L"].items()}
    with localcontext() as ctx:
        ctx.prec = 40
        I = (c["H+"] + c["OH-"] + c["Ac-"] + c["HCO3-"] + 4 * c["CO3-2"] + c["Na+"]) / 2
        assert abs(I - D(str(aq["ionic_strength_M"][i]))) <= D("1e-11") + I * D("1e-9")
        assert abs(
            c["H+"] + c["Na+"] - c["OH-"] - c["Ac-"] - c["HCO3-"] - 2 * c["CO3-2"]
        ) <= D("1e-10")
        gamma = (
            D(1)
            if model.endswith("ideal")
            else D(10) ** (-D("0.509") * (I.sqrt() / (1 + I.sqrt()) - D("0.3") * I))
        )
        a, b = (D(str(f["concentrations_mol_L"][x][i])) for x in ("A", "B"))
        expected, pH = liquid_reference._roots(a, b, b, gamma)
        for name, x in expected.items():
            assert abs(c[name] - x) <= D("1e-11") + x * D("1e-9")
        assert abs(D(str(aq["pH_activity"][i])) - pH) < D("1e-8")
        assert abs(D(str(aq["pH_concentration"][i])) + expected["H+"].log10()) < D(
            "1e-8"
        )
