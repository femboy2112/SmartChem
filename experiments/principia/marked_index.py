"""Opt-in exact suffix reuse for the source-only marked proton-transfer BFS.

This preserves vitriol_marked.search's charged attempts, including failed
edges. Its breadth-first order differs from index.Search's preorder.
"""
from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache

from experiments import vitriol_marked as marked

from .history import Inventory, forward_incidence


@dataclass(frozen=True)
class _Layer:
    attempts: int
    complete: bool
    reached: bool
    words: tuple[tuple[str, ...], ...]


def search(initial: dict[str, int], final: dict[str, int], *, depth: int, work: int) -> marked.SearchResult:
    """Return the original result type with the exact, possibly stopped, ordered prefix.

    Only use this recurrence for the closed inventory model. A different
    ancestor or visit policy would need additional state in the key.
    """
    provider, start, target, digest = marked._request(initial, final, depth, work)
    events = tuple(provider.events.values())
    # Both caches are private to this request. Target, provider, boundaries,
    # initial stock, constraints and registry order are constant in the closure.
    @lru_cache(maxsize=1024)
    def apply(stock: Inventory, index: int) -> Inventory | None:
        return forward_incidence(events[index], stock)

    @lru_cache(maxsize=1024)
    def layer(stock: Inventory, distance: int, remaining: int) -> _Layer:
        # One invocation accounts only for edges in the final layer at this
        # distance. Every earlier layer was exhausted by the outer loop.
        used = 0
        reached = False
        words = []
        for index, event in enumerate(events):
            if distance == 1:
                if used == remaining:
                    return _Layer(used, False, reached, tuple(words))
                used += 1
            after = apply(stock, index)
            if after is None:
                continue
            if distance == 1:
                reached = True
                if after == target:
                    words.append((event.mark,))
                continue
            # At most arity**(distance-1) attempts can occur below this row.
            cap = min(remaining - used, len(events) ** (distance - 1))
            suffix = layer(after, distance - 1, cap)
            used += suffix.attempts
            reached |= suffix.reached
            words.extend((event.mark, *word) for word in suffix.words)
            if not suffix.complete:
                return _Layer(used, False, reached, tuple(words))
        return _Layer(used, True, reached, tuple(words))

    routes = [()] if start == target else []
    used = 0
    status = "EXHAUSTED"
    try:
        for distance in range(1, depth + 1):
            batch = layer(start, distance, work - used)
            used += batch.attempts
            routes.extend(batch.words)
            if not batch.complete:
                status = "INCOMPLETE"
                break
            if not batch.reached:
                break
    finally:
        # Release prefix and stock entries even before cyclic collection.
        apply.cache_clear()
        layer.cache_clear()
    return marked.SearchResult(status, used, tuple(routes), digest, work, depth, provider.source.digest)
