"""Share literal, source-bound history suffixes while retaining route order."""
from __future__ import annotations

from dataclasses import dataclass

from smartchem.contracts import canonical_digest

from .history import (
    HistoryBudget,
    HistoryRequest,
    Inventory,
    LiftCertificate,
    Projection,
    SourceRelation,
    VerificationStatus,
    verify_history,
)

_DEFAULT_REPLAY = HistoryBudget()


@dataclass(frozen=True)
class WitnessNode:
    stock: Inventory
    mark: str | None = None
    successor: int | None = None


@dataclass(frozen=True)
class RouteRoot:
    request_digest: str
    node: int


@dataclass(frozen=True)
class HistoryCapsule:
    source_digest: str
    nodes: tuple[WitnessNode, ...]
    routes: tuple[RouteRoot, ...]

    @property
    def digest(self) -> str:
        return canonical_digest(("smartchem.research.history-capsule.v1", self))


class CapsuleBudgetExceeded(RuntimeError):
    """Capsule packing or independent replay exceeded the declared aperture."""


def _bounded_positions(requests: tuple[HistoryRequest, ...], limit: int) -> None:
    if type(limit) is not int or limit < 0:
        raise ValueError("capsule position limit must be a nonnegative integer")
    remaining = limit
    for request in requests:
        remaining -= len(request.reports)
        if remaining < 0:
            raise CapsuleBudgetExceeded("expanded route positions exceed the capsule limit")


def _check(
    source: SourceRelation, projection: Projection, request: HistoryRequest,
    certificate: LiftCertificate, trusted_source_digest: str, budget: HistoryBudget,
) -> None:
    status = verify_history(
        source, projection, request, certificate, trusted_source_digest=trusted_source_digest, budget=budget,
    )
    if status is VerificationStatus.UNRESOLVED:
        raise CapsuleBudgetExceeded("independent history replay exceeded its budget")
    if status is not VerificationStatus.VALID:
        raise ValueError("history witness failed independent replay")


def pack_lifts(
    source: SourceRelation, projection: Projection, requests: tuple[HistoryRequest, ...],
    certificates: tuple[LiftCertificate, ...], *, trusted_source_digest: str,
    position_limit: int = 16_384, replay_budget: HistoryBudget = _DEFAULT_REPLAY,
) -> HistoryCapsule:
    if source.digest != trusted_source_digest or len(requests) != len(certificates):
        raise ValueError("source or ordered request list does not match")
    _bounded_positions(requests, position_limit)
    nodes: dict[WitnessNode, int] = {}
    routes = []
    for request, certificate in zip(requests, certificates):
        if type(certificate) is not LiftCertificate:
            raise ValueError("only successful ordered lifts can be packed")
        _check(source, projection, request, certificate, trusted_source_digest, replay_budget)
        terminal = WitnessNode(certificate.inventories[-1])
        next_node = nodes.setdefault(terminal, len(nodes))
        for i in range(len(certificate.marks) - 1, -1, -1):
            value = WitnessNode(certificate.inventories[i], certificate.marks[i], next_node)
            next_node = nodes.setdefault(value, len(nodes))
        routes.append(RouteRoot(certificate.request_digest, next_node))
    return HistoryCapsule(source.digest, tuple(nodes), tuple(routes))


def unpack_lifts(
    source: SourceRelation, projection: Projection, requests: tuple[HistoryRequest, ...],
    capsule: HistoryCapsule, *, trusted_source_digest: str, trusted_capsule_digest: str,
    position_limit: int = 16_384, replay_budget: HistoryBudget = _DEFAULT_REPLAY,
) -> tuple[LiftCertificate, ...]:
    """Replay against both the trusted source and the caller's retained archive pin.

    A different valid mark can obey the identical projected history request.
    Replaying the request alone would allow that substitution.
    """
    if (source.digest != trusted_source_digest or capsule.source_digest != trusted_source_digest
            or type(capsule.nodes) is not tuple or type(capsule.routes) is not tuple
            or len(requests) != len(capsule.routes)):
        raise ValueError("capsule source or ordered request list does not match")
    _bounded_positions(requests, position_limit)
    if len(capsule.nodes) > sum(len(request.reports) for request in requests):
        raise ValueError("capsule carries extra witness nodes")
    for i, node in enumerate(capsule.nodes):
        if type(node) is not WitnessNode:
            raise ValueError("invalid witness node")
        if node.mark is None and node.successor is None:
            continue
        if (type(node.mark) is not str or not node.mark or type(node.successor) is not int
                or not 0 <= node.successor < i):
            raise ValueError("invalid witness successor")
    certificates = []
    visited = set()
    for request, route in zip(requests, capsule.routes):
        if (type(route) is not RouteRoot or type(route.node) is not int
                or not 0 <= route.node < len(capsule.nodes)):
            raise ValueError("invalid capsule route root")
        position = route.node
        stocks = []
        marks = []
        for _ in request.actions:
            visited.add(position)
            node = capsule.nodes[position]
            if node.successor is None:
                raise ValueError("capsule witness ends before its request")
            stocks.append(node.stock)
            marks.append(node.mark)
            position = node.successor
        visited.add(position)
        terminal = capsule.nodes[position]
        if terminal.successor is not None:
            raise ValueError("capsule witness exceeds its request")
        stocks.append(terminal.stock)
        certificate = LiftCertificate(route.request_digest, tuple(stocks), tuple(marks))
        _check(source, projection, request, certificate, trusted_source_digest, replay_budget)
        certificates.append(certificate)
    if len(visited) != len(capsule.nodes):
        raise ValueError("capsule carries unreferenced witness nodes")
    if capsule.digest != trusted_capsule_digest:
        raise ValueError("capsule digest differs from the caller's archive pin")
    return tuple(certificates)
