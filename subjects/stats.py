"""Descriptive statistics with exact (Fraction) arithmetic."""
from fractions import Fraction


def median(xs):
    if not xs:
        raise ValueError("empty")
    s = sorted(xs)
    n = len(s)
    if n % 2 == 1:
        return Fraction(s[n // 2])
    return Fraction(s[n // 2 - 1] + s[n // 2], 2)


def mode(xs):
    if not xs:
        raise ValueError("empty")
    counts = {}
    for x in xs:
        counts[x] = counts.get(x, 0) + 1
    best = max(counts.values())
    return min(x for x, c in counts.items() if c == best)


def variance(xs, sample=True):
    n = len(xs)
    if n < 2:
        raise ValueError("too few")
    mean = Fraction(sum(xs), n)
    ss = sum((x - mean) ** 2 for x in xs)
    return ss / (n - 1) if sample else ss / n


def percentile(xs, p):
    """Nearest-rank percentile."""
    if not xs or p < 0 or p > 100:
        raise ValueError("args")
    s = sorted(xs)
    if p == 0:
        return s[0]
    rank = -(-p * len(s) // 100)
    return s[rank - 1]
