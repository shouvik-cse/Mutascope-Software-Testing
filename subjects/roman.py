"""Roman numeral conversion."""

VALS = [(1000, "M"), (900, "CM"), (500, "D"), (400, "CD"), (100, "C"), (90, "XC"),
        (50, "L"), (40, "XL"), (10, "X"), (9, "IX"), (5, "V"), (4, "IV"), (1, "I")]
SYMS = {"I": 1, "V": 5, "X": 10, "L": 50, "C": 100, "D": 500, "M": 1000}


def to_roman(n):
    if not 0 < n < 4000:
        raise ValueError("range")
    out = []
    for v, s in VALS:
        while n >= v:
            out.append(s)
            n -= v
    return "".join(out)


def from_roman(s):
    if not s:
        raise ValueError("empty")
    total = 0
    prev = 0
    for ch in reversed(s):
        if ch not in SYMS:
            raise ValueError("symbol")
        v = SYMS[ch]
        if v < prev:
            total -= v
        else:
            total += v
            prev = v
    return total


def is_canonical(s):
    try:
        return to_roman(from_roman(s)) == s
    except ValueError:
        return False
