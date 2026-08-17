from src.validator import build_and_validate


def _raw(**overrides):
    base = {
        "title": "A Light in the Attic",
        "product_url": "https://books.toscrape.com/catalogue/a-light-in-the-attic_1000/index.html",
        "price_text": "£51.77",
        "availability_text": "In stock (22 available)",
        "rating_text": "Three",
        "description": None,
        "source_page": "https://books.toscrape.com/catalogue/page-1.html",
        "fetched_at": "2026-08-06T10:00:00Z",
    }
    base.update(overrides)
    return base


def test_valid_raw_record_produces_a_book_record():
    record, error = build_and_validate(_raw())
    assert error is None
    assert record is not None
    assert record.price_gbp == 51.77


def test_unparseable_price_goes_to_errors_not_books():
    record, error = build_and_validate(_raw(price_text="Contact us for price"))
    assert record is None
    assert error is not None
    assert "price" in error["reason"].lower()


def test_blank_title_fails_validation():
    record, error = build_and_validate(_raw(title="   "))
    assert record is None
    assert error is not None
