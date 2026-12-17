"""Composable minimum material requirements for ordered source events."""
from __future__ import annotations

from bisect import bisect_left
from collections import Counter
from dataclasses import dataclass
from operator import attrgetter

from .history import (
    EventKind,
    Inventory,
    Material,
    SourceRelation,
    _canonical_multiset,
    _check_kinds,
    inventory,
)


@dataclass(frozen=True)
class InventoryInterface:
    """An affine inventory update on the upward-closed domain `stock >= required`."""

    source_digest: str
    kinds: frozenset[EventKind]
    required: Inventory
    change: tuple[tuple[Material, int], ...]

    def __post_init__(self) -> None:
        if type(self.source_digest) is not str or not self.source_digest:
            raise ValueError("inventory interface requires a source digest")
        _check_kinds(self.kinds)
        if not _canonical_multiset(self.required, Material):
            raise ValueError("inventory interface requires canonical positive stock counts")
        if (type(self.change) is not tuple or any(
            type(item) is not tuple or len(item) != 2 or type(item[0]) is not Material
            or type(item[1]) is not int or item[1] == 0 for item in self.change
        ) or any(left[0] >= right[0] for left, right in zip(self.change, self.change[1:]))):
            raise ValueError("inventory change must be a canonical list of signed nonzero counts")
        required = dict(self.required)
        if any(required.get(material, 0) + delta < 0 for material, delta in self.change):
            raise ValueError("interface change exceeds its declared minimum available inventory")

    def then(self, following: InventoryInterface) -> InventoryInterface:
        """Compose ordered blocks from one source and boundary."""
        if self.source_digest != following.source_digest:
            raise ValueError("inventory interfaces require the same source and boundary")
        if self.kinds != following.kinds:
            raise ValueError("inventory interfaces require the same event-kind policy")
        needed = Counter(dict(self.required))
        change = Counter(dict(self.change))
        for material, count in following.required:
            needed[material] = max(needed[material], count - change[material])
        change.update(dict(following.change))
        return InventoryInterface(
            self.source_digest,
            self.kinds,
            inventory(+needed),
            tuple(sorted((material, delta) for material, delta in change.items() if delta)),
        )

    def apply(self, stock: Inventory) -> Inventory | None:
        """Return the final stock when every ordered requirement can be supplied."""
        if not _canonical_multiset(stock, Material):
            raise ValueError("stock must use canonical positive inventory counts")
        available = Counter(dict(stock))
        if any(available[material] < count for material, count in self.required):
            return None
        available.update(dict(self.change))
        return inventory(+available)


def compile_inventory_interface(
    source: SourceRelation,
    marks: tuple[str, ...],
    *,
    trusted_source_digest: str,
    kinds: frozenset[EventKind] = frozenset({EventKind.MODELED}),
    event_limit: int = 16_384,
) -> InventoryInterface:
    """Fold exact source marks into a prefix demand with a bounded event count."""
    if source.digest != trusted_source_digest:
        raise ValueError("inventory interface source digest does not match the pinned source")
    if type(event_limit) is not int or event_limit < 0:
        raise ValueError("inventory interface event limit must be a nonnegative integer")
    if type(marks) is not tuple or len(marks) > event_limit:
        raise ValueError("inventory interface marks must be an ordered tuple within the event limit")
    _check_kinds(kinds)
    change: Counter[Material] = Counter()
    needed: Counter[Material] = Counter()
    event_mark = attrgetter("mark")
    for mark in marks:
        if type(mark) is not str:
            raise ValueError("inventory interface marks must be strings")
        index = bisect_left(source.events, mark, key=event_mark)
        if index == len(source.events):
            raise ValueError("inventory interface mark unavailable in the pinned source")
        event = source.events[index]
        if event.mark != mark or event.kind not in kinds:
            raise ValueError("inventory interface mark or event kind unavailable in the pinned source")
        for material, count in event.inputs:
            needed[material] = max(needed[material], count - change[material])
        change.subtract(dict(event.inputs))
        change.update(dict(event.outputs))
    return InventoryInterface(
        source.digest,
        kinds,
        inventory(+needed),
        tuple(sorted((material, delta) for material, delta in change.items() if delta)),
    )
