"""Input domains and three black-box test-generation strategies.

RAND  uniform random sampling of each parameter's domain.
BVA   boundary-value / equivalence-partition sampling: each parameter is drawn
      from its domain's boundary set with probability 0.7, else at random.
ART   fixed-size-candidate-set adaptive random testing (FSCS-ART, k=10):
      among k random candidates, keep the one farthest (max-min distance)
      from all previously selected inputs of the same function.
"""
from __future__ import annotations

import math
import random
import string
from typing import Callable


class Domain:
    def random(self, rng: random.Random):
        raise NotImplementedError

    def boundary(self) -> list:
        return []

    def vec(self, v) -> list[float]:
        return [float(hash(repr(v)) % 1000) / 1000.0]

    def scale(self) -> list[float]:
        return [1.0] * len(self.vec(self.random(random.Random(0))))


class Int(Domain):
    def __init__(self, lo: int, hi: int, specials=()):
        self.lo, self.hi, self.specials = lo, hi, list(specials)

    def random(self, rng):
        return rng.randint(self.lo, self.hi)

    def boundary(self):
        b = {self.lo, self.lo + 1, self.hi - 1, self.hi, 0, 1, -1, *self.specials}
        return sorted(x for x in b if self.lo <= x <= self.hi)

    def vec(self, v):
        return [float(v)]

    def scale(self):
        return [float(max(1, self.hi - self.lo))]


class Choice(Domain):
    def __init__(self, values):
        self.values = list(values)

    def random(self, rng):
        return rng.choice(self.values)

    def boundary(self):
        return list(self.values)

    def vec(self, v):
        return [float(self.values.index(v)) if v in self.values else 0.0]

    def scale(self):
        return [float(max(1, len(self.values) - 1))]


class IntList(Domain):
    def __init__(self, maxlen: int, lo: int, hi: int, sorted_: bool = False, minlen: int = 0):
        self.maxlen, self.lo, self.hi, self.sorted_, self.minlen = maxlen, lo, hi, sorted_, minlen

    def _fin(self, xs):
        return sorted(xs) if self.sorted_ else xs

    def random(self, rng):
        n = rng.randint(self.minlen, self.maxlen)
        return self._fin([rng.randint(self.lo, self.hi) for _ in range(n)])

    def boundary(self):
        out = [[], [self.lo], [self.hi], [0], [1, 1], [self.lo, self.hi],
               [3, 1, 2], [2, 2, 2], list(range(self.maxlen)), list(range(self.maxlen, 0, -1))]
        out = [self._fin(x) for x in out if self.minlen <= len(x) <= self.maxlen]
        return out

    def vec(self, v):
        n = len(v)
        return [float(n), float(sum(v)) / max(1, n), float(min(v) if v else 0), float(max(v) if v else 0)]

    def scale(self):
        r = float(max(1, self.hi - self.lo))
        return [float(max(1, self.maxlen)), r, r, r]


class Str(Domain):
    def __init__(self, alphabet: str, maxlen: int, extra: Callable | None = None, p_extra=0.5):
        self.alphabet, self.maxlen, self.extra, self.p_extra = alphabet, maxlen, extra, p_extra

    def random(self, rng):
        if self.extra is not None and rng.random() < self.p_extra:
            return self.extra(rng)
        n = rng.randint(0, self.maxlen)
        return "".join(rng.choice(self.alphabet) for _ in range(n))

    def boundary(self):
        a = self.alphabet
        out = ["", a[0], a[-1], a[0] * 2, a[:2], a[:3][::-1], a[0] * self.maxlen]
        return [x for x in dict.fromkeys(out) if len(x) <= max(self.maxlen, 1)]

    def vec(self, v):
        v = str(v)
        return [float(len(v)), float(sum(map(ord, v)) % 97), float(len(set(v))),
                float(sum(c.isdigit() for c in v))]

    def scale(self):
        return [float(max(1, self.maxlen))] + [97.0, float(max(1, self.maxlen)), float(max(1, self.maxlen))]


class Custom(Domain):
    """Domain given by a random sampler plus an explicit boundary list."""

    def __init__(self, sampler: Callable, boundary=(), vec: Callable | None = None, scale=None):
        self.sampler, self._b, self._vec, self._scale = sampler, list(boundary), vec, scale

    def random(self, rng):
        return self.sampler(rng)

    def boundary(self):
        return [b for b in self._b]

    def vec(self, v):
        return self._vec(v) if self._vec else [float(len(repr(v)))]

    def scale(self):
        if self._scale:
            return self._scale
        return [1.0] * len(self.vec(self.random(random.Random(0))))


# ---------------------------------------------------------------------------

def _draw(domains, rng, mode):
    vals = []
    for d in domains:
        if mode == "BVA" and d.boundary() and rng.random() < 0.7:
            vals.append(rng.choice(d.boundary()))
        else:
            vals.append(d.random(rng))
    return tuple(vals)


def _vec(domains, args):
    out = []
    for d, a in zip(domains, args):
        s = d.scale()
        out.extend(x / max(1e-9, sc) for x, sc in zip(d.vec(a), s))
    return out


def _dist(u, v):
    return math.sqrt(sum((a - b) ** 2 for a, b in zip(u, v)))


def generate(domains: list[Domain], n: int, strategy: str, rng: random.Random, k: int = 10) -> list[tuple]:
    if strategy in ("RAND", "BVA"):
        return [_draw(domains, rng, strategy) for _ in range(n)]
    if strategy == "ART":
        chosen, vecs = [], []
        for _ in range(n):
            if not chosen:
                c = _draw(domains, rng, "RAND")
            else:
                best, best_d = None, -1.0
                for _ in range(k):
                    cand = _draw(domains, rng, "RAND")
                    cv = _vec(domains, cand)
                    d = min(_dist(cv, v) for v in vecs)
                    if d > best_d:
                        best, best_d = cand, d
                c = best
            chosen.append(c)
            vecs.append(_vec(domains, c))
        return chosen
    raise ValueError(strategy)


STRATEGIES = ["RAND", "BVA", "ART"]
LETTERS = string.ascii_letters
