"""#165. Both execution paths must disclose the same basis as the research API."""

import json
from dataclasses import replace

import pytest

from experiments.sandbox_foundation import admissibility as adm
from experiments.sandbox_foundation import sim_api_v2alpha as api
from experiments.sandbox_foundation.benchmarks.solid_equilibrium_xxiii import (
    run_solid_equilibrium_xxiii as h,
)

LEGACY, MOLAR = "as_tabulated_molal", "converted_to_molar"
MISMATCH = api.StandardStateVerdict.LEGACY_REPLAY_BASIS_MISMATCH
CONSISTENT = api.StandardStateVerdict.SOURCE_CONSISTENT_MOLAR


@pytest.fixture(scope="module", params=(LEGACY, MOLAR))
def case(request):
    basis = request.param
    world, _, initial, _ = h.build_calcite_world(standard_state_basis=basis)
    system = world.compartments[0].system
    standalone = system.integrate(initial["cell"], duration=1.0, n_samples=2)
    coupled = world.integrate(
        initial, duration=1.0, n_steps=1, require_certified_execution=True
    )
    spec = api.SimulationSpec(
        model=api.ModelSpec(
            "calcite_closed_dissolution", api.CalciteParams(standard_state_basis=basis)
        ),
        initial=tuple(
            api.SpeciesInventory("cell", s.name, s.phase.value, n)
            for s, n in initial["cell"].items()
        ),
        schedule=api.BoundarySchedule(
            (api.BoundaryPhase("dissolve", 1.0, 1, "closed", False),)
        ),
    )
    return basis, standalone.receipt, coupled.receipt, api.run(spec)


def test_legacy_temperature_match_does_not_confer_formula_validity(case):
    basis, standalone, coupled, _ = case
    verdict = MISMATCH if basis == LEGACY else CONSISTENT
    for rc in (standalone, coupled):
        assert verdict.value in rc.source_domain
        assert rc.source_domain.startswith("SUPPORTED") is (basis == MOLAR)
        assert rc.standard_state_verdict is verdict
        assert rc.standard_state_basis == basis
        assert "298.15 K" in rc.source_domain


def test_api_phase_and_wire_bind_the_raw_verdict(case):
    basis, _, coupled, result = case
    phase = result.receipts[0]
    assert phase.source_domain == coupled.source_domain
    assert phase.standard_state_verdict is coupled.standard_state_verdict
    wire = json.loads(json.dumps(api.result_to_dict(result), allow_nan=False))
    rung = wire["validation_ladder"][adm.WITHIN_DECLARED_FORMULA_DOMAIN]
    assert wire["receipts"][0]["source_domain"] == coupled.source_domain
    assert (
        wire["receipts"][0]["standard_state_basis"]
        == rung["standard_state_basis"]
        == basis
    )
    assert (
        wire["receipts"][0]["standard_state_verdict"] == rung["standard_state_verdict"]
    )
    assert rung["holds"] is (basis == MOLAR)
    assert (
        wire["validation_ladder"][adm.EMPIRICALLY_VALIDATED_WITHIN_MEASURED_BAND][
            "holds"
        ]
        is False
    )


def test_api_rejects_receipt_basis_swap_or_unsupported_label(case):
    basis, _, _, result = case
    rc = result.receipts[0]
    for mutation in (
        {"standard_state_basis": MOLAR if basis == LEGACY else LEGACY},
        {"standard_state_verdict": CONSISTENT if basis == LEGACY else MISMATCH},
        {"source_domain": "SUPPORTED"},
    ):
        with pytest.raises(api.SimulationSpecError, match="SOURCE_DOMAIN"):
            replace(result, receipts=(replace(rc, **mutation),))


@pytest.mark.parametrize("mode", ["nominal", "phreeqc_effective"])
def test_all_seven_operating_constants_name_their_actual_standard_state(mode):
    for basis in (LEGACY, MOLAR):
        world, *_ = h.build_calcite_world(mode, standard_state_basis=basis)
        reactions = world.compartments[0].system.reactions
        assert len(reactions) == 7
        for reaction in reactions:
            law = reaction.rate_law
            constant = getattr(law, "ksp", None) or law.K
            assert ("1 mol/kg" in constant.units) is (basis == LEGACY)
            assert ("1 mol/L" in constant.units) is (basis == MOLAR)
            assert basis in constant.source


def test_one_conflicting_or_unlabelled_constant_blocks_a_consistency_claim():
    def laws(basis):
        world, *_ = h.build_calcite_world(standard_state_basis=basis)
        return list(world.compartments[0].system.reactions)

    converted, legacy = laws(MOLAR), laws(LEGACY)
    law = converted[-1].rate_law
    ambiguous = replace(
        converted[-1], rate_law=replace(law, K=replace(law.K, units="dimensionless"))
    )
    for last in (legacy[-1], ambiguous):
        reactions = converted[:-1] + [last]
        label = adm.source_domain_label([("cell", r) for r in reactions], 298.15)
        assert not label.startswith("SUPPORTED")
        assert "MIXED_OR_INCOMPLETE_BASIS" in label


def test_builder_substitution_cannot_relabel_legacy_constants(monkeypatch):
    real_builder = h.build_calcite_world

    def substituted(*args, **kwargs):
        return real_builder(*args, **dict(kwargs, standard_state_basis=LEGACY))

    monkeypatch.setattr(h, "build_calcite_world", substituted)
    with pytest.raises(api.SimulationSpecError, match="SOURCE_DOMAIN"):
        api._BUILDERS["calcite_closed_dissolution"].claim_rungs(api.CalciteParams())


def test_temperature_only_and_undeclared_bases_cannot_buy_a_verdict():
    world, *_ = h.build_calcite_world()
    r = world.compartments[0].system.reactions[0]
    k = replace(r.rate_law.ksp, units="dimensionless", source="converted_to_molar")
    law = replace(r.rate_law, ksp=k)
    report = adm.source_domain([("cell", replace(r, rate_law=law))], 298.15)
    assert report.verdict is None and report.basis is None
    assert "temperature only" in report.label
    assert "formula-domain" not in report.label
    assert not adm.source_domain_label([("cell", r)], 310.0).startswith("SUPPORTED")
    for basis in (None, [MOLAR], "molar"):
        with pytest.raises(ValueError, match="standard_state_basis"):
            h.build_calcite_world(standard_state_basis=basis)
        with pytest.raises(api.SimulationSpecError, match="standard_state_basis"):
            api.standard_state_verdict(api.CalciteParams(standard_state_basis=basis))
