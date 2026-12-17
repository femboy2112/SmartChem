"""Exact finite graph diagnostics for material residuals in the research sandbox."""

from dataclasses import dataclass
from fractions import Fraction as F


@dataclass(frozen=True)
class Incidence:
    """An ordered, oriented unit-metric multigraph. Each edge has its own channel."""

    vertices: int
    edges: tuple[tuple[int, int], ...]

    def __post_init__(self):
        if type(self.vertices) is not int or not 1 <= self.vertices <= 64:
            raise ValueError("Green diagnostic requires 1..64 vertices")
        if type(self.edges) is not tuple or len(self.edges) > 256:
            raise ValueError("Green diagnostic requires a tuple of at most 256 edges")
        for edge in self.edges:
            if (type(edge) is not tuple or len(edge) != 2
                    or any(type(i) is not int or not 0 <= i < self.vertices for i in edge)
                    or edge[0] == edge[1]):
                raise ValueError("invalid oriented edge")

    def components(self) -> tuple[tuple[int, ...], ...]:
        adjacent = [[] for _ in range(self.vertices)]
        for tail, head in self.edges:
            adjacent[tail].append(head)
            adjacent[head].append(tail)
        unseen = set(range(self.vertices))
        components = []
        for first in range(self.vertices):
            if first not in unseen:
                continue
            unseen.remove(first)
            stack, members = [first], [first]
            while stack:
                for other in adjacent[stack.pop()]:
                    if other in unseen:
                        unseen.remove(other)
                        stack.append(other)
                        members.append(other)
            components.append(tuple(sorted(members)))
        return tuple(components)

    def divergence(self, flow) -> tuple[F, ...]:
        amounts = _exact_vector(flow, len(self.edges))
        out = [F(0)] * self.vertices
        for (tail, head), value in zip(self.edges, amounts):
            out[tail] -= value
            out[head] += value
        return tuple(out)

    def gradient(self, potential) -> tuple[F, ...]:
        values = _exact_vector(potential, self.vertices)
        return tuple(values[head] - values[tail] for tail, head in self.edges)


def _exact_vector(values, n) -> tuple[F, ...]:
    if type(values) is not tuple or len(values) != n:
        raise ValueError("exact vector dimension mismatch")
    if any(type(v) not in (int, F) for v in values):
        raise ValueError("exact int or Fraction coordinates required")
    return tuple(F(v) for v in values)


def _center(graph, residual):
    means = [F(0)] * graph.vertices
    for component in graph.components():
        mean = sum(residual[i] for i in component) / len(component)
        for i in component:
            means[i] = mean
    return tuple(means), tuple(r - m for r, m in zip(residual, means))


def _laplacian(graph):
    result = [[F(0)] * graph.vertices for _ in range(graph.vertices)]
    for tail, head in graph.edges:
        result[tail][tail] += 1
        result[head][head] += 1
        result[tail][head] -= 1
        result[head][tail] -= 1
    return result


def _eliminate(matrix, rhs, index):
    """One exact SPD elimination, keeping the row for back substitution."""
    row = {j: matrix[index][j] / matrix[index][index] for j in rhs if j != index}
    constant = rhs.pop(index) / matrix[index][index]
    for i in rhs:
        scale = matrix[i][index]
        if scale:
            rhs[i] -= scale * constant
            for j, coefficient in row.items():
                matrix[i][j] -= scale * coefficient
    return index, constant, row


def _solve_grounded(matrix, rhs, order):
    rows = [_eliminate(matrix, rhs, i) for i in order]
    potential = [F(0)] * len(matrix)
    for i, constant, row in reversed(rows):
        potential[i] = constant - sum(value * potential[j] for j, value in row.items())
    return tuple(potential)


@dataclass(frozen=True)
class GreenCertificate:
    harmonic: tuple[F, ...]
    potential: tuple[F, ...]
    flow: tuple[F, ...]
    squared_norm_mol2: F

    @property
    def flow_correctable(self) -> bool:
        return not any(self.harmonic)


def green_certificate(graph: Incidence, residual_mol: tuple[F, ...], *,
                      eliminate_first: tuple[int, ...] = ()) -> GreenCertificate:
    """Ground one potential per component. Optionally Schur-reduce an interior block.

    The remaining potential is solved exactly and eliminated coordinates are reconstructed.
    The certificate corrects the component-centered portion of the input.
    """
    residual = _exact_vector(residual_mol, graph.vertices)
    harmonic, centered = _center(graph, residual)
    matrix = _laplacian(graph)
    roots = {part[0] for part in graph.components()}
    rhs = {i: centered[i] for i in range(graph.vertices) if i not in roots}
    if (type(eliminate_first) is not tuple or any(type(i) is not int for i in eliminate_first)
            or len(set(eliminate_first)) != len(eliminate_first) or not set(eliminate_first) <= rhs.keys()):
        raise ValueError("Schur interior must name distinct non-grounded vertices")
    interior = set(eliminate_first)
    order = eliminate_first + tuple(i for i in rhs if i not in interior)
    potential = _solve_grounded(matrix, rhs, order)
    flow = graph.gradient(potential)
    return GreenCertificate(harmonic, potential, flow, sum((v * v for v in flow), F(0)))


def verify_green(graph: Incidence, residual_mol: tuple[F, ...], certificate: GreenCertificate) -> bool:
    """Check the primal/dual optimality equations without invoking matrix elimination."""
    residual = _exact_vector(residual_mol, graph.vertices)
    harmonic = _exact_vector(certificate.harmonic, graph.vertices)
    potential = _exact_vector(certificate.potential, graph.vertices)
    flow = _exact_vector(certificate.flow, len(graph.edges))
    if type(certificate.squared_norm_mol2) is not F:
        return False
    difference = tuple(r - h for r, h in zip(residual, harmonic))
    for component in graph.components():
        root = component[0]
        if (potential[root] != 0 or sum(difference[i] for i in component) != 0
                or any(harmonic[i] != harmonic[root] for i in component)):
            return False
    return (graph.divergence(flow) == difference and graph.gradient(potential) == flow
            and sum(v * v for v in flow) == certificate.squared_norm_mol2)


def flow_error_squared_bound(graph: Incidence, residual_mol: tuple[F, ...],
                             potential: tuple[F, ...]) -> F:
    """Rigorous upper bound for squared flow error from an exact trial potential."""
    _, centered = _center(graph, _exact_vector(residual_mol, graph.vertices))
    divergence = graph.divergence(graph.gradient(potential))
    return sum((len(c) * (len(c) - 1) * sum((centered[i] - divergence[i]) ** 2 for i in c[1:])
                for c in graph.components()), F(0))


@dataclass(frozen=True)
class StressProbe:
    lower_mol2: F
    upper_mol2: F
    apertures_used: int
    verdict: str


def probe_stress(graph: Incidence, residual_mol: tuple[F, ...], limit_mol2: F,
                 apertures: tuple[tuple[int, ...], ...]) -> StressProbe:
    """Refine a centered-stress threshold verdict using nested trial supports."""
    if type(limit_mol2) not in (int, F) or limit_mol2 < 0:
        raise ValueError("the stress limit must be a nonnegative exact number")
    if type(apertures) is not tuple or not 1 <= len(apertures) <= graph.vertices:
        raise ValueError("expected a bounded nonempty sequence of apertures")
    grounded = {component[0] for component in graph.components()}
    available = set(range(graph.vertices)) - grounded
    previous = None
    for aperture in apertures:
        if (type(aperture) is not tuple or any(type(i) is not int for i in aperture)
                or len(set(aperture)) != len(aperture) or not set(aperture) <= available
                or (previous is not None and not previous < set(aperture))):
            raise ValueError("apertures must strictly expand distinct non-grounded vertices")
        previous = set(aperture)

    _, rhs = _center(graph, _exact_vector(residual_mol, graph.vertices))
    lower, upper = F(0), None
    for used, aperture in enumerate(apertures, 1):
        potential = _solve_grounded(_laplacian(graph), {i: rhs[i] for i in aperture}, aperture)
        dual = 2 * sum(x * p for x, p in zip(rhs, potential)) - sum(z * z for z in graph.gradient(potential))
        ceiling = dual + flow_error_squared_bound(graph, rhs, potential)
        lower = max(lower, dual)
        upper = ceiling if upper is None else min(upper, ceiling)
        if upper <= limit_mol2:
            return StressProbe(lower, upper, used, "WITHIN")
        if lower > limit_mol2:
            return StressProbe(lower, upper, used, "EXCEEDS")
    return StressProbe(lower, upper, len(apertures), "UNRESOLVED")


def cycle_discrepancy(graph: Incidence, observed_mol: tuple[F, ...],
                      reference_mol: tuple[F, ...]) -> tuple[F, ...]:
    """Extract the divergence-free part of the difference between two ordered histories."""
    diff = tuple(a - b for a, b in zip(_exact_vector(observed_mol, len(graph.edges)),
                                     _exact_vector(reference_mol, len(graph.edges))))
    grad = green_certificate(graph, graph.divergence(diff)).flow
    return tuple(d - g for d, g in zip(diff, grad))
