"""House apportionment between states by the methods the United States used, applied to population or to
population plus alpha times land area (the Norwegian base).

- 1910 and 1930: Webster (major fractions; divisors n + 1/2), every state at least one seat.
- 1940 onwards: Huntington-Hill (equal proportions; divisors sqrt(n(n+1))), every state at least one seat.
Both are implemented as priority lists, which is how the Census computes them.
"""
from __future__ import annotations

import heapq
import math


def _priority(base: dict, seats: int, divisor) -> dict:
    alloc = {s: 1 for s in base}
    heap = [(-base[s] / divisor(1), s) for s in base]
    heapq.heapify(heap)
    for _ in range(seats - len(base)):
        _, s = heapq.heappop(heap)
        alloc[s] += 1
        heapq.heappush(heap, (-base[s] / divisor(alloc[s]), s))
    return alloc


def huntington_hill(base: dict, seats: int) -> dict:
    return _priority(base, seats, lambda n: math.sqrt(n * (n + 1)))


def webster(base: dict, seats: int) -> dict:
    return _priority(base, seats, lambda n: n + 0.5)


def apportion(base: dict, seats: int, method: str) -> dict:
    return {'webster': webster, 'huntington_hill': huntington_hill}[method](base, seats)
