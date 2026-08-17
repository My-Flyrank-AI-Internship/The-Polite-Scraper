from src.normalizer import normalize_price


def test_normalize_price_basic():
    assert normalize_price("£51.77") == 51.77


def test_normalize_price_thousands_separator():
    assert normalize_price("£1,234.56") == 1234.56


def test_normalize_price_invalid_string_returns_none():
    assert normalize_price("Free!") is None


def test_normalize_price_empty_string_returns_none():
    assert normalize_price("") is None
