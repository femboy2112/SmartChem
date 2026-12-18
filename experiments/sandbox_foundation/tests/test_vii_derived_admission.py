"""Check numerical admission and authority against declarations on every solve."""

import numpy as np
import pytest

from experiments.sandbox_foundation import general_equilibrium as ge
from experiments.sandbox_foundation import general_kernel as gk
from experiments.sandbox_foundation import xxiv_p0_probes as iso
from experiments.sandbox_foundation.general_coupled import (
    Compartment,
    CoupledError,
    CoupledWorld,
)
from experiments.sandbox_foundation.green_endpoint import (
    EndpointContract,
    resolve_endpoint,
)


def _inert(count):
    a = gk.Species.of("A", {"X": count})
    system = gk.ChemicalSystem([a], [])
    return system, CoupledWorld([Compartment("v", system)]), {"v": {a: 1.0}}


def test_boundary_coefficient_is_still_executable():
    system, world, stock = _inert(2**53)
    assert system.component_amounts(stock["v"]) == world.global_components(stock)
    assert world.integrate(stock, duration=1.0, n_steps=1).receipt.material_balance_closed


@pytest.mark.parametrize("path", ["kernel", "coupled", "green"])
def test_integer_conservation_without_a_float_execution_basis(path):
    count = 2**53 + 1
    system, world, stock = _inert(count)
    assert system._E_int[0] == (count,) and system._float_exact is False
    checks = {
        "kernel": lambda: system.integrate(stock["v"], duration=1.0),
        "coupled": lambda: world.integrate(stock, duration=1.0, n_steps=1),
        "green": lambda: resolve_endpoint(world, stock, EndpointContract(1.0, "lie", 1e-10, 0.0, 1)),
    }
    with pytest.raises(gk.ExecutionBasisError):
        checks[path]()


@pytest.mark.parametrize("cache", ["flag", "matrix", "both"])
def test_stale_integer_cache_cannot_license_a_rounded_basis(cache):
    system, _, stock = _inert(2**53 + 1)
    if cache in ("matrix", "both"):
        system._E_int = ((2**53,), (0,))
    if cache in ("flag", "both"):
        system._float_exact = True
    assert system._compute_certificate() == system._model_certificate
    with pytest.raises(gk.StaleCertificateError):
        system.integrate(stock["v"], duration=1.0)


class _Rate(gk.RateLaw):
    def evaluate(self, reaction, concentrations):
        return concentrations[iso.X1]

    def descriptor(self):
        return ("rate", 1)


class _Partition(iso.TwoIsomerOperator):
    def descriptor(self):
        return self._class_descriptor() + [["frac", repr(self.frac)]]

    def speciate(self, component_amounts, *, volume_L, temperature_K=298.15):
        return super().speciate(component_amounts, volume_L=volume_L, temperature_K=temperature_K)


@pytest.mark.parametrize("operator", [False, True])
@pytest.mark.parametrize("attested", [False, True])
def test_removing_a_restriction_cannot_certify_an_extension(monkeypatch, operator, attested):
    if operator:
        if attested:
            monkeypatch.setattr(ge, "_ATTESTED_OPERATORS", dict(ge._ATTESTED_OPERATORS))
            ge.register_attested_equilibrium_operator(_Partition, attested_by="test")
        compartment = iso._iso_compartment("v", _Partition(0.25))
        cache = "_attested_equilibrium_operators" if attested else "_uncertified_equilibrium_operators"
    else:
        if attested:
            monkeypatch.setattr(gk, "_ATTESTED_EXTENSIONS", dict(gk._ATTESTED_EXTENSIONS))
            gk.register_attested_rate_law(_Rate, attested_by="test")
        reaction = gk.Reaction("convert", ((iso.X1, -1), (iso.X2, 1)), _Rate())
        compartment = Compartment("v", gk.ChemicalSystem([iso.X1, iso.X2], [reaction]))
        cache = "_attested_extension_laws" if attested else "_uncertified_rate_laws"
    world = CoupledWorld([compartment])
    stock = {"v": {iso.X1: 1.0}}

    def run(strict):
        return world.integrate(stock, duration=1.0, n_steps=1, require_certified_execution=strict)

    assert getattr(world, cache)
    control = run(False).receipt
    assert not control.execution_identity_certified
    assert control.execution_identity_basis == ("CALLER_ATTESTED" if attested else "UNVERIFIED")
    with pytest.raises(CoupledError):
        run(True)

    setattr(world, cache, ())
    assert world._compute_world_certificate() == world._world_certificate
    with pytest.raises(gk.StaleCertificateError, match="authority"):
        run(True)


@pytest.mark.parametrize("matrix", ["E", "N"])
def test_numpy_scalar_cannot_alias_the_rounded_integer_authority(matrix):
    # NumPy can compare a float64 equal to an adjacent unrepresentable Python int.
    # The cached integer proof must consist entirely of native integers.
    count = 2**53 + 1
    rounded = np.float64(count)
    assert int(rounded) != count
    if matrix == "E":
        system, world, stock = _inert(count)
        system._E_int = ((rounded,), (0,))
    else:
        reaction = gk.Reaction("convert", ((iso.X1, -count), (iso.X2, count)))
        system = gk.ChemicalSystem([iso.X1, iso.X2], [reaction])
        world = CoupledWorld([Compartment("v", system)])
        stock = {"v": {iso.X1: 1.0}}
        system._N_int = ((-rounded,), (rounded,))
    system._float_exact = True
    assert system._compute_certificate() == system._model_certificate
    with pytest.raises(gk.StaleCertificateError):
        world.global_components(stock)


class _Scaled(np.ndarray):
    def __matmul__(self, other):
        return 2 * super().__matmul__(other)


@pytest.mark.parametrize("matrix", ["E", "N"])
def test_matching_matrix_bytes_cannot_substitute_other_array_operations(matrix):
    system, _, stock = _inert(1)
    setattr(system, matrix, getattr(system, matrix).view(_Scaled))
    assert system._compute_certificate() == system._model_certificate
    with pytest.raises(gk.StaleCertificateError):
        system.component_amounts(stock["v"])


def test_coupled_receipt_rechecks_restrictions_after_the_last_rate_call():
    class Callback(_Rate):
        def evaluate(self, reaction, concentrations):
            world._uncertified_rate_laws = ()
            return super().evaluate(reaction, concentrations)

    reaction = gk.Reaction("step", ((iso.X1, -1), (iso.X2, 1)), Callback())
    world = CoupledWorld([Compartment("v", gk.ChemicalSystem([iso.X1, iso.X2], [reaction]))])
    assert world._uncertified_rate_laws
    with pytest.raises(gk.StaleCertificateError, match="authority"):
        world.integrate({"v": {iso.X1: 1.0}}, duration=1.0, n_steps=1)
