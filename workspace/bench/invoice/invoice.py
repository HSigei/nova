"""Tiny invoicing helpers."""


def line_total(qty, unit_price, discount_pct=0):
    """Total for one line, after a percentage discount, rounded to cents."""
    total = qty * unit_price
    total = total * (1 - discount_pct / 100)
    return round(total, 2)


def invoice_total(lines, vat_pct=16):
    """Sum of line totals plus VAT (Kenya: 16%)."""
    subtotal = 0
    for line in lines:
        subtotal += line_total(**line)
    return round(subtotal * (1 + vat_pct / 100), 2)


def split_evenly(amount, people):
    """Split an amount in cents-exact shares; the first shares absorb the remainder."""
    cents = round(amount * 100)
    base, extra = divmod(cents, people)
    return [(base + (1 if i < extra else 0)) / 100 for i in range(people)]
