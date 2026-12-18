"""OPERATION XXV-1 (#165) -- LIVE calcite world vs PHREEQC, both standard-state bases.  MODEL-vs-MODEL.

The shared databases and different activity conventions make this a numerical comparison.
Keep the XXIV dilute metric separate from a conversion using the final solution volume.

Hosted ci.yml has no phreeqpython, so this module skips there; the science workflow (.github/workflows/science.yml)
installs a hash-locked phreeqpython and FAILS on any skip of this file.

Metric (as in OPERATION_XXIV_SOURCE_GROUNDING.md II-B): kernel Ca_total (mol/L) / (PHREEQC Ca_total (mol/kgw) * rho_w*)
- 1, rho_w* = 0.997047 kg/L.  Recorded: molar -0.0071%, legacy molal +0.298%.  Tolerances below are stated, not fitted.
"""
from __future__ import annotations

import hashlib
import math

import pytest

from experiments.sandbox_foundation import admissibility as adm
from experiments.sandbox_foundation import sim_api_v2alpha as api
from experiments.sandbox_foundation import standard_state as ss
from experiments.sandbox_foundation.benchmarks.solid_equilibrium_xxiii import (
    run_solid_equilibrium_xxiii as h,
)

solver = pytest.importorskip("phreeqpython")

# The archival reference stored moles under a molality label. Retain the exact amount pin.
PHREEQC_CA_AMOUNT_FROZEN = 1.2300690436987488e-4
XXIII_SHA256 = "96d28bdea0614e9f3edc880a24ea45e592a443e1407be3efd71ec56f00b52791"
MOLAR_REL_DOCUMENTED, MOLAR_TOL = -7.1e-5, 1.0e-5     # -0.0071% +/- 0.001 percentage points
LEGACY_REL_DOCUMENTED, LEGACY_TOL = 2.98e-3, 1.0e-4   # +0.298% +/- 0.01 percentage points
INIT = (api.SpeciesInventory("cell", "CaCO3(s)", "solid", 0.01),
        api.SpeciesInventory("cell", "H2O", "pure_liquid", 55.34),
        api.SpeciesInventory("cell", "H+", "aqueous", 1e-7),
        api.SpeciesInventory("cell", "OH-", "aqueous", 1e-7))
CA = ("Ca+2", "CaCO3(aq)", "CaHCO3+", "CaOH+")


@pytest.fixture(scope="module")
def ref():
    return h.phreeqc_reference()


def _kernel_ca(basis):
    sched = api.BoundarySchedule((api.BoundaryPhase("dissolve", 6000.0, 60, "closed", False),))
    res = api.run(api.SimulationSpec(
        model=api.ModelSpec("calcite_closed_dissolution", api.CalciteParams(standard_state_basis=basis)),
        initial=INIT, schedule=sched, solver=api.SolverOptions(rtol=1e-10, atol=1e-18)))
    return sum(res.final_frame.amount("cell", s) for s in CA), res


def _selected(water_kg):
    """Separate equilibrium input and reporting path in the same pinned reference solver."""
    h._pinned_bytes(h.PHREEQC_DAT)
    pp = solver.PhreeqPython(database=h.PHREEQC_DAT.name, database_directory=h.DB_DIR)
    pp.ip.run_string(f"""SOLUTION 1
 temp 25
 water {water_kg}
 units mol/kgw
EQUILIBRIUM_PHASES 1
 Calcite 0 10
SELECTED_OUTPUT 1
 -reset false
 -totals Ca
 -saturation_indices Calcite
USER_PUNCH 1
 -headings mass_kgw volume_L aH_m
 10 PUNCH TOT("water"), SOLN_VOL, ACT("H+")
END
""")
    rows = pp.ip.get_selected_output_array()
    return dict(zip(rows[0], rows[-1], strict=True))


def test_live_phreeqc_reproduces_the_frozen_reference(ref):
    archived = h.HERE / "result_solid_equilibrium_xxiii.json"
    assert hashlib.sha256(archived.read_bytes()).hexdigest() == XXIII_SHA256
    assert ref["SI_calcite"] == pytest.approx(0.0, abs=1e-9)
    ca_species = ("Ca+2", "CaCO3", "CaHCO3+", "CaOH+")
    molality = math.fsum(ref["species_molal"][k] for k in ca_species)
    assert ref["Ca_total_molal"] == pytest.approx(molality, rel=1e-10, abs=0)
    assert ref["Ca_total_mol"] == pytest.approx(PHREEQC_CA_AMOUNT_FROZEN, rel=1e-9, abs=0)
    assert h.RESULT != archived
    for water in (1, 2):
        deck = _selected(water)
        assert -math.log10(deck["aH_m"]) == pytest.approx(ref["pH"], abs=1e-9)
        assert abs(deck["si_Calcite"]) < 1e-9
        ca = deck["Ca(mol/kgw)"]
        kgw, volume = deck["mass_kgw"], deck["volume_L"]
        assert ca == pytest.approx(ref["Ca_total_molal"], rel=1e-8, abs=0)
        assert ca * kgw == pytest.approx(water * ref["Ca_total_mol"], rel=1e-8, abs=0)
        assert kgw == pytest.approx(water * ref["water_mass_kg"], rel=1e-8, abs=0)
        assert volume == pytest.approx(water * ref["volume_L"], rel=1e-8, abs=0)
        assert kgw / volume == pytest.approx(ref["kgw_per_L"], rel=1e-8, abs=0)
        assert ca * kgw / volume == pytest.approx(ref["Ca_total_molar"], rel=1e-8, abs=0)
    assert "Ca_total_molar_via_density" not in ref
    # A matching synthetic molar state must give zero residuals in the new XXIII output.
    # In particular, using solution density instead of kg water per litre would fail.
    # Transport the *activity* independently before taking the logarithm.
    same = {"Ca_total_M": ca * kgw / volume, "pH_activity": -math.log10(deck["aH_m"] * 0.997047),
            "I_M": ref["I_molal"] * kgw / volume}
    residuals = h._agreement(same, ref)
    assert max(map(abs, residuals.values())) < 1e-8
    assert set(residuals) == {"Ca_total_rel_diff", "I_rel_diff", "pH_molal_standard_diff"}
    # Copying a molal pH into a molar report fabricates agreement.
    raw = h._agreement(dict(same, pH_activity=ref["pH"]), ref)
    assert raw["pH_molal_standard_diff"] == pytest.approx(-0.00128436891046846, abs=1e-13)
    # A made-up final water/volume ratio affects ionic strength, never the pH scale.
    altered = h._agreement(same, dict(ref, kgw_per_L=ref["kgw_per_L"] / 2))
    assert altered["pH_molal_standard_diff"] == residuals["pH_molal_standard_diff"]
    assert altered["I_rel_diff"] == pytest.approx(1.0, abs=3e-8)


def test_molar_basis_agrees_with_live_phreeqc_model_vs_model(ref):
    ca, res = _kernel_ca("converted_to_molar")
    rel = ca / (ref["Ca_total_molal"] * ss.RHO_W_25C_KG_PER_L) - 1.0
    assert rel == pytest.approx(MOLAR_REL_DOCUMENTED, abs=MOLAR_TOL), f"MODEL-vs-MODEL Ca rel diff {rel:.3e}"
    rung = res.validation_ladder[adm.COMPARED_TO_REFERENCE_IMPLEMENTATION]
    assert rung["holds"] is True and rung["scope"] == "RECORDED_XXIII_S4_BENCHMARK"
    assert rung["recorded_Ca_rel_diff"] == pytest.approx(rel, abs=MOLAR_TOL)
    assert res.validation_ladder[adm.EMPIRICALLY_VALIDATED_WITHIN_MEASURED_BAND]["holds"] is False


def test_legacy_basis_shows_the_disclosed_gap_against_live_phreeqc(ref):
    ca, res = _kernel_ca("as_tabulated_molal")
    rel = ca / (ref["Ca_total_molal"] * ss.RHO_W_25C_KG_PER_L) - 1.0
    assert rel == pytest.approx(LEGACY_REL_DOCUMENTED, abs=LEGACY_TOL), f"MODEL-vs-MODEL Ca rel diff {rel:.3e}"
    rung = res.validation_ladder[adm.COMPARED_TO_REFERENCE_IMPLEMENTATION]
    assert rung["holds"] is False and rung["scope"] == "RECORDED_XXIII_S4_BENCHMARK"
    assert rung["recorded_Ca_rel_diff"] == pytest.approx(rel, abs=LEGACY_TOL)
    assert res.validation_ladder[adm.WITHIN_DECLARED_FORMULA_DOMAIN]["holds"] is False
    assert res.validation_ladder[adm.EMPIRICALLY_VALIDATED_WITHIN_MEASURED_BAND]["holds"] is False
