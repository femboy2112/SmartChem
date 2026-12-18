"""Inventory admission and execution must address the very same species slots."""

import pytest

from experiments.sandbox_foundation.general_coupled import (
    Compartment,
    CoupledError,
    CoupledWorld,
)
from experiments.sandbox_foundation.general_kernel import (
    ChemicalSystem,
    KernelError,
    Species,
    StaleCertificateError,
)
from experiments.sandbox_foundation.green_coupled import (
    record_coupled_ledger,
    verify_coupled_ledger,
)
from experiments.sandbox_foundation.green_endpoint import (
    EndpointContract,
    resolve_endpoint,
    verify_endpoint,
)

A, B, EXTRA = (Species.of(name, {name: 1}) for name in ("A", "B", "Extra"))
REQUEST = EndpointContract(1.0, "lie", 1e-10, 0.0, 1)


def _case():
    system = ChemicalSystem([A, B], [])
    world = CoupledWorld([Compartment("v", system)])
    return system, world, {"v": {A: 1.0, B: 0.5}}


def test_valid_stocks_replay_and_an_undeclared_species_is_refused():
    system, world, stock = _case()
    result = resolve_endpoint(world, stock, REQUEST)
    assert result.endpoint_mol == (1.0, 0.5)
    assert verify_endpoint(world, stock, REQUEST, result)
    assert system.component_amounts(stock["v"]) == world.global_components(stock) == {
        "A": 1.0, "B": 0.5, "charge": 0.0
    }
    stock["v"][EXTRA] = 100.0
    with pytest.raises(CoupledError, match="unknown species"):
        verify_endpoint(world, stock, REQUEST, result)
    with pytest.raises(KernelError, match="unknown species"):
        system.integrate(stock["v"], duration=1.0)


@pytest.mark.parametrize("operation", [
    "kernel", "feed", "coupled", "kernel totals", "world totals",
    "ledger", "ledger replay", "endpoint", "endpoint replay",
])
def test_a_stale_index_cannot_discard_or_relabel_a_hundred_moles(operation):
    system, world, stock = _case()
    result = resolve_endpoint(world, stock, REQUEST)
    system._index[EXTRA] = 0
    assert system._compute_certificate() == system._model_certificate
    assert world._compute_world_certificate() == world._world_certificate
    stock["v"][EXTRA] = 100.0
    ledger = REQUEST.ledger_contract(1)
    checks = {
        "kernel": lambda: system.integrate(stock["v"], duration=1.0),
        "feed": lambda: system.integrate({}, source={EXTRA: 100.0}, duration=1.0),
        "coupled": lambda: world.integrate(stock, duration=1.0, n_steps=1),
        "kernel totals": lambda: system.component_amounts(stock["v"]),
        "world totals": lambda: world.global_components(stock),
        "ledger": lambda: record_coupled_ledger(world, stock, ledger),
        "ledger replay": lambda: verify_coupled_ledger(world, stock, ledger, result.trials[0].ledger),
        "endpoint": lambda: resolve_endpoint(world, stock, REQUEST),
        "endpoint replay": lambda: verify_endpoint(world, stock, REQUEST, result),
    }
    with pytest.raises(StaleCertificateError, match="species index"):
        checks[operation]()


class _WrongLookup(dict):
    """Dictionary equality cannot check how a subclass executes slot lookups."""

    def __getitem__(self, key):
        return 1 - super().__getitem__(key)


@pytest.mark.parametrize("cache", ["species", "slots"])
@pytest.mark.parametrize("change", ["missing", "swapped", "bool", "float", "subclass"])
def test_derivation_requires_exact_positions_even_for_inert_species(cache, change):
    system, world, _ = _case()
    holder, attribute = (system, "_index") if cache == "species" else (world, "_slot")
    index = getattr(holder, attribute)
    a, b = index
    if change == "missing":
        del index[b]
    elif change == "swapped":
        index[a], index[b] = index[b], index[a]
    elif change == "bool":
        index[a] = False  # equal to 0, but NumPy would use a logical mask
    elif change == "float":
        index[b] = 1.0
    else:
        setattr(holder, attribute, _WrongLookup(index))
    with pytest.raises(StaleCertificateError, match="species index|slot map"):
        world._verify_world_certificate()


@pytest.mark.parametrize("attribute", ["n_slots", "_comp"])
def test_derived_layout_requires_plain_dimension_and_lookup(attribute):
    _, world, _ = _case()
    if attribute == "n_slots":
        world.n_slots = float(world.n_slots)
    else:
        world._comp = _WrongLookup(world._comp)
    with pytest.raises(StaleCertificateError, match="slot map"):
        world._verify_world_certificate()
