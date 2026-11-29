"""Triangle classification (classic testing benchmark)."""


def classify(a, b, c):
    if a <= 0 or b <= 0 or c <= 0:
        return "invalid"
    x, y, z = sorted([a, b, c])
    if x + y <= z:
        return "invalid"
    if x == y and y == z:
        return "equilateral"
    if x * x + y * y == z * z:
        return "right"
    if x == y or y == z:
        return "isosceles"
    return "scalene"


def heron16(a, b, c):
    """16 * area^2 (integer form of Heron's formula), -1 if not a triangle."""
    if classify(a, b, c) == "invalid":
        return -1
    p = a + b + c
    return p * (-a + b + c) * (a - b + c) * (a + b - c)


def perimeter_band(a, b, c):
    if classify(a, b, c) == "invalid":
        return None
    p = a + b + c
    if p < 10:
        return "small"
    elif p < 30:
        return "medium"
    return "large"
