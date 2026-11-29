"""Business rules: shipping cost and grading."""


def shipping_cost(weight_g, zone, express, member):
    if weight_g <= 0 or zone not in (1, 2, 3):
        raise ValueError("input")
    if weight_g <= 500:
        base = 50
    else:
        base = 50 + ((weight_g - 501) // 500 + 1) * 20
    if zone == 2:
        base = base * 3 // 2
    elif zone == 3:
        base *= 2
    if express:
        base += 100 if zone == 1 else 150
    if member and base > 200:
        base -= base // 10
    if member and not express and weight_g <= 1000:
        base = min(base, 60)
    return base


def grade(score, late_days):
    if score < 0 or score > 100 or late_days < 0:
        raise ValueError("input")
    penalty = min(late_days * 5, 30)
    final = max(score - penalty, 0)
    if final >= 90:
        return "A"
    elif final >= 80:
        return "B"
    elif final >= 65:
        return "C"
    elif final >= 50:
        return "D"
    return "F"
