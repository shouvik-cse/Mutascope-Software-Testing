"""Input domains and hand-seeded realistic faults for every subject program.

Faults are written to imitate common real-defect classes (off-by-one, wrong
boundary, missing case, wrong variable, wrong constant/units, missing or
misplaced statement, wrong operator inside a larger expression).  Several of
them are deliberately *not* single-token edits so that they are not trivially
identical to any first-order mutant.
"""
from __future__ import annotations

from mutascope.generators import Choice, Custom, Int, IntList, Str

# ---------------------------------------------------------------- helpers ----

def _roman_sampler(rng):
    vals = [(1000, "M"), (900, "CM"), (500, "D"), (400, "CD"), (100, "C"), (90, "XC"),
            (50, "L"), (40, "XL"), (10, "X"), (9, "IX"), (5, "V"), (4, "IV"), (1, "I")]
    r = rng.random()
    if r < 0.6:
        n = rng.randint(1, 3999)
        out = []
        for v, s in vals:
            while n >= v:
                out.append(s)
                n -= v
        return "".join(out)
    if r < 0.8:
        return "".join(rng.choice("IVXLCDM") for _ in range(rng.randint(1, 6)))
    return "".join(rng.choice("IVXLCDMA") for _ in range(rng.randint(0, 5)))


def _luhn_sampler(rng):
    n = rng.randint(1, 16)
    digits = [rng.randint(0, 9) for _ in range(n)]
    if rng.random() < 0.5 and n >= 2:  # make it valid
        body = digits[:-1]
        total = 0
        for i, d in enumerate(reversed(body)):
            if i % 2 == 0:
                d *= 2
                if d > 9:
                    d -= 9
            total += d
        digits[-1] = (10 - total % 10) % 10
    s = "".join(map(str, digits))
    if rng.random() < 0.1:
        s = s[:-1] + "a"
    return s


def _isbn10_sampler(rng):
    d = [rng.randint(0, 9) for _ in range(9)]
    chk = (11 - sum((10 - i) * v for i, v in enumerate(d)) % 11) % 11
    s = "".join(map(str, d)) + ("X" if chk == 10 else str(chk))
    r = rng.random()
    if r < 0.25:
        i = rng.randint(0, 9)
        s = s[:i] + str(rng.randint(0, 9)) + s[i + 1:]
    elif r < 0.35:
        s = s[:-1]
    elif r < 0.45:
        i = rng.randint(0, 8)
        s = s[:i] + "X" + s[i + 1:]
    elif r < 0.55:
        s = s[:3] + "-" + s[3:]
    return s


def _isbn13_sampler(rng):
    d = [rng.randint(0, 9) for _ in range(12)]
    chk = (10 - sum((1 if i % 2 == 0 else 3) * v for i, v in enumerate(d)) % 10) % 10
    s = "".join(map(str, d)) + str(chk)
    r = rng.random()
    if r < 0.3:
        i = rng.randint(0, 12)
        s = s[:i] + str(rng.randint(0, 9)) + s[i + 1:]
    elif r < 0.4:
        s = s[:-1]
    elif r < 0.5:
        s = s + "0"
    elif r < 0.6:
        s = s[:3] + "-" + s[3:]
    return s


def _intervals_sampler(rng):
    out = []
    for _ in range(rng.randint(0, 6)):
        s = rng.randint(0, 30)
        out.append((s, s + rng.randint(0, 10)))
    return out


def _iv_vec(v):
    return [float(len(v)), float(sum(e - s for s, e in v)), float(min((s for s, _ in v), default=0))]


def _txs_sampler(rng):
    return [(rng.choice("DWX"), rng.randint(-5, 200)) for _ in range(rng.randint(0, 8))]


def _txs_vec(v):
    return [float(len(v)), float(sum(a for _, a in v)), float(sum(k == "W" for k, _ in v))]


def _rle_sampler(rng):
    r = rng.random()
    if r < 0.6:  # a valid encoding
        parts = []
        for _ in range(rng.randint(0, 4)):
            parts.append(str(rng.choice([1, 2, 3, 9, 10, 12])) + rng.choice("abZ"))
        return "".join(parts)
    return "".join(rng.choice("012ab") for _ in range(rng.randint(0, 6)))


def _words_sampler(rng):
    words = ["a", "b", "the", "The", "cat", "cat.", "dog!", "x"]
    return " ".join(rng.choice(words) for _ in range(rng.randint(0, 9)))


YEAR = Int(1890, 2110, specials=[1900, 2000, 2004, 2100, 1999, 2001])
MONTH = Int(-1, 14, specials=[1, 2, 3, 4, 11, 12, 13])
DAY = Int(-1, 33, specials=[1, 28, 29, 30, 31, 32])

SPECS = {
    "triangle": {
        "classify": [Int(-2, 20, [3, 4, 5, 6, 8, 10, 12, 13])] * 3,
        "heron16": [Int(-2, 20, [3, 4, 5, 6, 8, 10])] * 3,
        "perimeter_band": [Int(-2, 20, [3, 4, 10]), Int(-2, 20, [3, 4, 10]), Int(-2, 20, [3, 4, 10])],
    },
    "dates": {
        "is_leap": [YEAR],
        "days_in_month": [YEAR, MONTH],
        "day_of_year": [YEAR, MONTH, DAY],
        "next_day": [YEAR, MONTH, DAY],
        "weekday": [YEAR, MONTH, DAY],
    },
    "roman": {
        "to_roman": [Int(-5, 4005, [3999, 4000, 4, 9, 14, 40, 90, 400, 900, 1994])],
        "from_roman": [Str("IVXLCDM", 8, _roman_sampler, 0.8)],
        "is_canonical": [Str("IVXLCDM", 8, _roman_sampler, 0.8)],
    },
    "searching": {
        "binary_search": [IntList(8, -5, 15, sorted_=True), Int(-6, 16)],
        "lower_bound": [IntList(8, -5, 15, sorted_=True), Int(-6, 16)],
        "insertion_sort": [IntList(8, -9, 9)],
        "merge_sorted": [IntList(6, -5, 10, sorted_=True), IntList(6, -5, 10, sorted_=True)],
    },
    "intervals": {
        "merge_intervals": [Custom(_intervals_sampler, [[], [(0, 0)], [(1, 3), (3, 5)], [(1, 5), (2, 3)],
                                                        [(5, 9), (1, 2)], [(0, 10), (10, 10), (11, 12)]], _iv_vec)],
        "overlap_len": [Custom(lambda r: (lambda s: (s, s + r.randint(0, 10)))(r.randint(0, 20)),
                               [(0, 0), (0, 5), (5, 10), (3, 3)], lambda v: [float(v[0]), float(v[1])]),
                        Custom(lambda r: (lambda s: (s, s + r.randint(0, 10)))(r.randint(0, 20)),
                               [(0, 0), (0, 5), (5, 10), (4, 6)], lambda v: [float(v[0]), float(v[1])])],
        "total_covered": [Custom(_intervals_sampler, [[], [(1, 3), (3, 5)], [(1, 5), (2, 3)], [(2, 2)]], _iv_vec)],
        "gaps": [Custom(_intervals_sampler, [[], [(1, 3), (3, 5)], [(0, 40)], [(5, 9)]], _iv_vec),
                 Int(-2, 10, [0]), Int(0, 45, [40])],
    },
    "bank": {
        "apply_transactions": [Int(-50, 300, [0, 100]),
                               Custom(_txs_sampler, [[], [("W", 100)], [("D", 0)], [("W", 150)], [("X", 5)],
                                                     [("W", 50), ("W", 51)]], _txs_vec),
                               Choice([0, 50, 100])],
        "compound": [Int(-5, 100000, [0, 1, 9999, 10000]), Int(0, 2000, [0, 1, 500]), Int(-1, 30, [0, 1])],
        "loan_fee": [Int(-10, 60000, [0, 1, 2500, 1250, 2499, 25000, 50000, 12500]),
                     Int(500, 850, [649, 650, 651, 749, 750, 751])],
    },
    "textproc": {
        "is_palindrome": [Str("abAB 1,!", 8)],
        "caesar": [Str("abyzAYZ !", 8), Int(-30, 30, [0, 1, 25, 26, 27, -1, -26])],
        "rle_encode": [Str("aab", 10)],
        "rle_decode": [Str("012ab", 6, _rle_sampler, 0.6)],
        "top_words": [Str("ab ", 6, _words_sampler, 0.8), Int(-1, 5, [0, 1, 2])],
    },
    "checksums": {
        "luhn_valid": [Str("0123456789", 16, _luhn_sampler, 0.85)],
        "isbn10_valid": [Str("0123456789X", 11, _isbn10_sampler, 0.85)],
        "isbn13_valid": [Str("0123456789", 14, _isbn13_sampler, 0.85)],
    },
    "numtheory": {
        "gcd": [Int(-50, 200, [0, 1, 12, 18]), Int(-50, 200, [0, 1, 12, 18])],
        "lcm": [Int(-30, 60, [0, 1, 4, 6]), Int(-30, 60, [0, 1, 4, 6])],
        "is_prime": [Int(-5, 500, [2, 3, 4, 9, 25, 49, 97, 121, 169, 289, 361])],
        "prime_factors": [Int(-5, 500, [2, 4, 8, 9, 12, 49, 97, 360, 194, 499])],
        "modpow": [Int(-10, 50, [0, 1, 2]), Int(-1, 40, [0, 1, 2, 3]), Int(-1, 30, [0, 1, 2, 7])],
    },
    "stats": {
        "median": [IntList(9, -10, 10)],
        "mode": [IntList(9, -4, 4)],
        "variance": [IntList(7, -10, 10), Choice([True, False])],
        "percentile": [IntList(9, -10, 10), Int(-5, 105, [0, 1, 25, 50, 99, 100, 101])],
    },
    "shipping": {
        "shipping_cost": [Int(-10, 3000, [0, 1, 500, 501, 1000, 1001, 1500, 1501]), Int(0, 4, [1, 2, 3]),
                          Choice([True, False]), Choice([True, False])],
        "grade": [Int(-5, 105, [0, 49, 50, 64, 65, 79, 80, 89, 90, 100]), Int(-1, 10, [0, 1, 2, 6, 7])],
    },
}

# (fault id, defect class, description, old text, new text)
FAULTS = {
    "triangle": [
        ("T1", "boundary", "degenerate triangle accepted", "if x + y <= z:", "if x + y < z:"),
        ("T2", "missing-case", "isosceles misses x==y", "if x == y or y == z:", "if y == z:"),
        ("T3", "missing-check", "Heron ignores invalid triangles", "        return -1\n", "        pass\n"),
        ("T4", "wrong-order", "sides sorted descending", "x, y, z = sorted([a, b, c])", "x, y, z = sorted([a, b, c], reverse=True)"),
        ("T5", "wrong-operator", "sign typo in Heron product", "* (a + b - c)", "* (a + b + c)"),
        ("T6", "boundary", "band threshold shifted", "if p < 30:", "if p <= 30:"),
    ],
    "dates": [
        ("D1", "wrong-constant", "century rule uses 200", "if y % 100 == 0:", "if y % 200 == 0:"),
        ("D2", "missing-case", "November has 31 days", "m in (4, 6, 9, 11)", "m in (4, 6, 9)"),
        ("D3", "off-by-one", "loop includes current month", "for k in range(1, m):", "for k in range(1, m + 1):"),
        ("D4", "wrong-constant", "rollover assumes 30-day months", "if d < days_in_month(y, m):\n        return (y, m, d + 1)",
         "if d < 30:\n        return (y, m, d + 1)"),
        ("D5", "boundary", "January/February shift wrong", "if m < 3:\n        y -= 1", "if m < 2:\n        y -= 1"),
        ("D6", "missing-statement", "leap rule ignores 400", "    if y % 400 == 0:\n        return True\n", ""),
    ],
    "roman": [
        ("R1", "missing-case", "no 90 (XC) entry", '(100, "C"), (90, "XC"),', '(100, "C"),'),
        ("R2", "boundary", "upper range inclusive", "if not 0 < n < 4000:", "if not 0 < n <= 4000:"),
        ("R3", "boundary", "subtractive rule on equal values", "if v < prev:", "if v <= prev:"),
        ("R4", "misplaced-statement", "prev updated on subtraction too",
         "            total += v\n            prev = v", "            total += v\n        prev = v"),
        ("R5", "missing-check", "empty string returns 0", 'if not s:\n        raise ValueError("empty")', "if not s:\n        return 0"),
    ],
    "searching": [
        ("S1", "boundary", "loop guard excludes single element", "while lo <= hi:", "while lo < hi:"),
        ("S2", "off-by-one", "initial lower index", "lo, hi = 0, len(arr) - 1", "lo, hi = 1, len(arr) - 1"),
        ("S3", "off-by-one", "lower_bound shrinks past mid", "            hi = mid\n", "            hi = mid - 1 if mid > 0 else mid\n"),
        ("S4", "boundary", "insertion loop stops at index 1", "while j >= 0 and arr[j] > key:", "while j > 0 and arr[j] > key:"),
        ("S5", "off-by-one", "tail of b skipped", "out.extend(b[j:])", "out.extend(b[j + 1:])"),
    ],
    "intervals": [
        ("I1", "boundary", "touching intervals not merged", "if s <= out[-1][1]:", "if s < out[-1][1]:"),
        ("I2", "wrong-expression", "nested interval shrinks end", "max(out[-1][1], e)", "e"),
        ("I3", "wrong-function", "abs instead of clamp", "return max(0, min(a[1], b[1]) - max(a[0], b[0]))",
         "return abs(min(a[1], b[1]) - max(a[0], b[0]))"),
        ("I4", "off-by-one", "inclusive length", "sum(e - s for s, e", "sum(e - s + 1 for s, e"),
        ("I5", "missing-statement", "gap clipping to hi lost", "out.append((cur, min(s, hi)))", "out.append((cur, s))"),
    ],
    "bank": [
        ("B1", "boundary", "withdrawal to exact limit rejected", "if balance - amt >= -overdraft:", "if balance - amt > -overdraft:"),
        ("B2", "boundary", "zero amount accepted", "if amt <= 0:", "if amt < 0:"),
        ("B3", "boundary", "credit tier boundary", "elif credit >= 650:", "elif credit > 650:"),
        ("B4", "wrong-constant", "fee cap mis-typed", "if fee > 500:\n        fee = 500", "if fee > 5000:\n        fee = 5000"),
        ("B5", "missing-check", "unknown kind treated as deposit", 'if kind == "D":', 'if kind != "W":'),
        ("B6", "wrong-order", "minimum before percentage tiering", "if fee < 25:\n        fee = 25", "if amount < 2500:\n        fee = 25"),
    ],
    "textproc": [
        ("X1", "wrong-predicate", "digits ignored in palindrome", "if c.isalnum()]", "if c.isalpha()]"),
        ("X2", "missing-statement", "upper-case wrap lost", "chr((ord(c) - 65 + k) % 26 + 65)", "chr(ord(c) + k)"),
        ("X3", "wrong-expression", "multi-digit counts broken", "num = num * 10 + int(ch)", "num = int(ch)"),
        ("X4", "missing-statement", "final run dropped for len>2", "    out.append(str(run) + s[-1])\n    return",
         "    if len(s) <= 2:\n        out.append(str(run) + s[-1])\n    return"),
        ("X5", "wrong-order", "tie-break not alphabetical", "key=lambda kv: (-kv[1], kv[0])", "key=lambda kv: -kv[1]"),
        ("X6", "missing-check", "zero count accepted", 'if num == 0:\n                raise ValueError("count")', "pass"),
    ],
    "checksums": [
        ("C1", "wrong-parity", "doubles even positions", "if i % 2 == 1:", "if i % 2 == 0:"),
        ("C2", "boundary", "subtract 9 only above 10", "if d > 9:", "if d > 10:"),
        ("C3", "missing-check", "X accepted anywhere", 'if ch == "X" and i == 9:', 'if ch == "X":'),
        ("C4", "wrong-constant", "ISBN-13 weights swapped", "w = 1 if i % 2 == 0 else 3", "w = 3 if i % 2 == 0 else 1"),
        ("C5", "missing-statement", "hyphens not stripped (ISBN-13)", 's = s.replace("-", "")\n    if len(s) != 13', "if len(s) != 13"),
    ],
    "numtheory": [
        ("N1", "boundary", "squares of primes reported prime", "while i * i <= n:\n        if n % i", "while i * i < n:\n        if n % i"),
        ("N2", "missing-statement", "last factor dropped", "    if n > 1:\n        out.append(n)\n", ""),
        ("N3", "missing-check", "negative gcd", "a, b = abs(a), abs(b)", "a, b = a, b"),
        ("N4", "wrong-constant", "1 % m special case lost", "result = 1 % m", "result = 1"),
        ("N5", "wrong-expression", "lcm sign", "return abs(a * b) // gcd(a, b)", "return a * b // gcd(a, b)"),
        ("N6", "boundary", "2 reported composite", "return n == 2", "return False"),
    ],
    "stats": [
        ("A1", "off-by-one", "even median uses wrong pair", "s[n // 2 - 1] + s[n // 2]", "s[n // 2] + s[n // 2 + 1 if n > 2 else 0]"),
        ("A2", "wrong-function", "mode tie returns largest", "return min(x for x, c in counts.items() if c == best)",
         "return max(x for x, c in counts.items() if c == best)"),
        ("A3", "wrong-default", "population/sample swapped", "return ss / (n - 1) if sample else ss / n", "return ss / n if sample else ss / (n - 1)"),
        ("A4", "rounding", "floor instead of ceil rank", "rank = -(-p * len(s) // 100)", "rank = max(1, p * len(s) // 100)"),
        ("A5", "boundary", "p=100 rejected", "p > 100:", "p >= 100:"),
    ],
    "shipping": [
        ("P1", "off-by-one", "weight band offset", "(weight_g - 501) // 500 + 1", "(weight_g - 500) // 500 + 1"),
        ("P2", "wrong-operator", "true division yields float cost", "base = base * 3 // 2", "base = base * 3 / 2"),
        ("P3", "missing-case", "member cap applies to express", "if member and not express and", "if member and"),
        ("P4", "wrong-constant", "penalty cap 25", "min(late_days * 5, 30)", "min(late_days * 5, 25)"),
        ("P5", "boundary", "C/D boundary", "elif final >= 65:", "elif final > 65:"),
        ("P6", "wrong-operator", "member discount threshold", "if member and base > 200:", "if member or base > 200:"),
    ],
}
