"""Account transactions, compound interest and loan fees (integer cents)."""


def apply_transactions(balance, txs, overdraft=0):
    rejected = 0
    for kind, amt in txs:
        if amt <= 0:
            rejected += 1
            continue
        if kind == "D":
            balance += amt
        elif kind == "W":
            if balance - amt >= -overdraft:
                balance -= amt
            else:
                rejected += 1
        else:
            rejected += 1
    return balance, rejected


def compound(principal, rate_bp, years):
    if principal < 0 or years < 0:
        raise ValueError("negative")
    for _ in range(years):
        principal += principal * rate_bp // 10000
    return principal


def loan_fee(amount, credit):
    if amount <= 0:
        return 0
    if credit >= 750:
        pct = 1
    elif credit >= 650:
        pct = 2
    else:
        pct = 4
    fee = amount * pct // 100
    if fee < 25:
        fee = 25
    if fee > 500:
        fee = 500
    return fee
