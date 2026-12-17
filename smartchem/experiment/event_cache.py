"""Opt-in bounded reuse of literal built-in typed-event enumerations."""
from __future__ import annotations

from typing import TYPE_CHECKING

from ..verification import EnumerationCache, EnumerationCacheStats

if TYPE_CHECKING:
    from ..category import Molecule


class EventExpansionCache:
    """Reuse an immutable producer result and its completeness flag.

    Each entry carries the existing verifier's canonical work closure. The cache
    holds raw producer outputs; the search still checks stock, ancestors, depth,
    budgets and receipt counters at every occurrence. Call clear after replacing
    producer code in-process, as for the verifier's enumeration cache.
    """

    def __init__(self, *, enabled: bool = True) -> None:
        if type(enabled) is not bool:
            raise TypeError("EventExpansionCache.enabled must be a bool")
        self._enabled = enabled
        self._cache = EnumerationCache(
            max_entries=32,
            max_transforms=512,
            max_entry_transforms=128,
            max_retained_size=16_384,
            max_entry_size=4_096,
            max_entry_work_nodes=1_024,
        )

    def clear(self) -> None:
        """Discard entries and their work closures."""
        self._cache.clear()

    def stats(self) -> EnumerationCacheStats:
        """Report physical reuse separately from the search's logical work."""
        return self._cache.stats()

    def _reuse(self, key: tuple, materials: tuple[Molecule, ...], compute) -> tuple[tuple, bool]:
        if self._enabled and _material_units(materials) <= 1_024:
            return self._cache.get_or_compute(key, compute)
        return compute()


def _material_units(materials: tuple[Molecule, ...]) -> int:
    """Count graph entries and label lengths retained by literal cache keys."""
    return sum(
        1 + len(molecule.bonds) + len(molecule.state) + sum(1 + len(atom) for atom in molecule.atoms)
        for molecule in materials
    )
