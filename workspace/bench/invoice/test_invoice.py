from invoice import line_total, invoice_total, split_evenly


def test_line_total_plain():
    assert line_total(3, 100) == 300


def test_line_total_discount():
    assert line_total(2, 50, discount_pct=10) == 90


def test_invoice_total():
    lines = [{"qty": 1, "unit_price": 100}, {"qty": 2, "unit_price": 50, "discount_pct": 10}]
    assert invoice_total(lines) == 220.4


def test_split_evenly():
    assert split_evenly(10, 3) == [3.34, 3.33, 3.33]
    assert sum(split_evenly(0.1, 3)) == 0.1 or abs(sum(split_evenly(0.1, 3)) - 0.1) < 1e-9


def test_split_float_cents():
    assert split_evenly(19.99, 1) == [19.99]
