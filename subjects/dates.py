"""Gregorian calendar utilities."""


def is_leap(y):
    if y % 400 == 0:
        return True
    if y % 100 == 0:
        return False
    return y % 4 == 0


def days_in_month(y, m):
    if m < 1 or m > 12:
        raise ValueError("month")
    if m == 2:
        return 29 if is_leap(y) else 28
    if m in (4, 6, 9, 11):
        return 30
    return 31


def day_of_year(y, m, d):
    if d < 1 or d > days_in_month(y, m):
        raise ValueError("day")
    total = 0
    for k in range(1, m):
        total += days_in_month(y, k)
    return total + d


def next_day(y, m, d):
    if d < 1 or d > days_in_month(y, m):
        raise ValueError("day")
    if d < days_in_month(y, m):
        return (y, m, d + 1)
    if m < 12:
        return (y, m + 1, 1)
    return (y + 1, 1, 1)


def weekday(y, m, d):
    """0 = Sunday (Sakamoto's method)."""
    t = [0, 3, 2, 5, 0, 3, 5, 1, 4, 6, 2, 4]
    if m < 1 or m > 12:
        raise ValueError("month")
    if m < 3:
        y -= 1
    return (y + y // 4 - y // 100 + y // 400 + t[m - 1] + d) % 7
