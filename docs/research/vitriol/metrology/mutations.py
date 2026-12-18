"""Show why neither a loose residual nor the old amount pin suffices."""

import json

from experiments.sandbox_foundation.tests import test_xxv_calcite_live_phreeqc as checks


def exercise():
    good = checks.h.phreeqc_reference()
    observed = {}
    for case, mutation in (
        ("correct", {}),
        ("label_amount_as_molality", {"Ca_total_molal": good["Ca_total_mol"]}),
        ("substitute_solution_density", {"kgw_per_L": good["density_kg_per_L"]}),
        (
            "mass_instead_of_volume",
            {"Ca_total_molar": good["Ca_total_mol"] / good["water_mass_kg"]},
        ),
        (
            "substitute_dilute_factor",
            {"Ca_total_molar": good["Ca_total_molal"] * 0.997047},
        ),
        ("initial_water_mass", {"water_mass_kg": 1.0}),
        ("assume_unit_volume", {"volume_L": 1.0}),
        ("stale_species", {"species_molal": dict(good["species_molal"], CaCO3=0)}),
        ("wrong_frozen_amount", {"Ca_total_mol": good["Ca_total_molal"]}),
    ):
        try:
            checks.test_live_phreeqc_reproduces_the_frozen_reference(good | mutation)
        except AssertionError:
            observed[case] = "REJECTED"
        else:
            observed[case] = "ACCEPTED"
        assert (observed[case] == "ACCEPTED") == (case == "correct"), case
    return observed


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("verification requires Python assertions")
    print(json.dumps(exercise(), indent=2, sort_keys=True))
