"""Exact temporal edge-cut certificates for small directed event streams."""

from collections import deque
from dataclasses import dataclass
from typing import Iterable


@dataclass(frozen=True)
class CutCertificate:
    """Equal-valued crossing upper bound and feasible-flow lower bound."""

    value: int
    births: tuple[int, ...]
    flow: tuple[int, ...]


class TemporalNetwork:
    """Vertices 0..size-1; event (time, tail, head) takes one discrete tick."""

    def __init__(
        self, size: int, horizon: int, events: Iterable[tuple[int, int, int]]
    ) -> None:
        if type(size) is not int or type(horizon) is not int or size < 2 or horizon < 0:
            raise ValueError("need at least two vertices and a nonnegative horizon")
        self.size = size
        self.horizon = horizon
        self.events = tuple(tuple(e) for e in events)
        times = [{0, horizon} for _ in range(size)]
        for e in self.events:
            if len(e) != 3 or any(type(x) is not int for x in e):
                raise ValueError("each event is an integer (time, tail, head) triple")
            t, u, v = e
            if not (0 <= t < horizon and 0 <= u < size and 0 <= v < size):
                raise ValueError("event outside the network")
            times[u].add(t)
            times[v].add(t + 1)
        states = tuple((u, t) for u, ts in enumerate(times) for t in sorted(ts))
        index = {state: i for i, state in enumerate(states)}
        self._states = states
        self._index = index
        infinite = len(self.events) + 1
        arcs = []
        for u, ts in enumerate(times):
            tt = sorted(ts)
            arcs.extend(
                (index[u, a], index[u, b], infinite) for a, b in zip(tt, tt[1:])
            )
        arcs.extend((index[u, t], index[v, t + 1], 1) for t, u, v in self.events)
        self._arcs = tuple(arcs)

    def _endpoint_ids(self, source: int, sink: int) -> tuple[int, int]:
        if (
            type(source) is not int
            or type(sink) is not int
            or source == sink
            or not (0 <= source < self.size and 0 <= sink < self.size)
        ):
            raise ValueError("endpoints must be distinct vertex indices")
        return self._index[source, 0], self._index[sink, self.horizon]

    def cut_events(self, births: tuple[int, ...]) -> tuple[int, ...]:
        """Indices of events crossing the persistent cut defined by births."""
        if len(births) != self.size or any(
            type(x) is not int or not (0 <= x <= self.horizon + 1) for x in births
        ):
            raise ValueError("invalid entry times")
        return tuple(
            i
            for i, (t, u, v) in enumerate(self.events)
            if births[u] <= t and t + 1 < births[v]
        )

    def verify(self, source: int, sink: int, proof: CutCertificate) -> bool:
        """Check cut and flow feasibility without finding any augmenting path."""
        s, t = self._endpoint_ids(source, sink)
        if (not isinstance(proof, CutCertificate) or type(proof.value) is not int
                or not isinstance(proof.births, tuple) or not isinstance(proof.flow, tuple)):
            return False
        try:
            cuts = self.cut_events(proof.births)
        except (TypeError, ValueError):
            return False
        if (
            proof.births[source] != 0
            or proof.births[sink] != self.horizon + 1
            or len(cuts) != proof.value
            or len(proof.flow) != len(self._arcs)
        ):
            return False
        excess = [0] * len(self._states)
        for (u, v, c), f in zip(self._arcs, proof.flow):
            if type(f) is not int or not (0 <= f <= c):
                return False
            excess[u] += f
            excess[v] -= f
        return all(
            a == (proof.value if i == s else -proof.value if i == t else 0)
            for i, a in enumerate(excess)
        )

    def minimum_cut(self, source: int, sink: int) -> CutCertificate:
        """Return the exact minimum with an independently checkable witness."""
        s, t = self._endpoint_ids(source, sink)
        adjacent: list[list[tuple[int, int]]] = [[] for _ in self._states]
        residual = []
        for j, (u, v, c) in enumerate(self._arcs):
            adjacent[u].append((v, 2 * j))
            adjacent[v].append((u, 2 * j + 1))
            residual.extend((c, 0))
        total = 0
        while True:
            prev = [None] * len(self._states)
            prev[s] = (s, -1)
            q = deque([s])
            while q and prev[t] is None:
                u = q.popleft()
                for v, e in adjacent[u]:
                    if prev[v] is None and residual[e]:
                        prev[v] = (u, e)
                        q.append(v)
            if prev[t] is None:
                break
            route = []
            v = t
            while v != s:
                u, e = prev[v]
                route.append(e)
                v = u
            delta = min(residual[e] for e in route)
            for e in route:
                residual[e] -= delta
                residual[e ^ 1] += delta
            total += delta
        births = [self.horizon + 1] * self.size
        for j, (u, time) in enumerate(self._states):
            if prev[j] is not None:
                births[u] = min(births[u], time)
        answer = CutCertificate(total, tuple(births), tuple(residual[1::2]))
        if not self.verify(source, sink, answer):
            raise ArithmeticError("residual cut certificate is inconsistent")
        return answer
