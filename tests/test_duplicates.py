from src.models import BookRecord
from src.storage import dedupe_by_url


def _make(url: str, title: str) -> BookRecord:
    return BookRecord(
        title=title,
        product_url=url,
        price_text="£10.00",
        price_gbp=10.00,
        availability_text="In stock (1 available)",
        rating_text="Three",
        description=None,
        source_page="https://books.toscrape.com/catalogue/page-1.html",
        fetched_at="2026-08-06T10:00:00Z",
    )


def test_duplicate_product_urls_collapse_to_one_record():
    url = "https://books.toscrape.com/catalogue/some-book_1/index.html"
    records = [_make(url, "Some Book"), _make(url, "Some Book (duplicate fetch)")]
    deduped = dedupe_by_url(records)
    assert len(deduped) == 1
    assert str(deduped[0].product_url) == url


def test_distinct_urls_are_all_kept():
    records = [
        _make("https://books.toscrape.com/catalogue/book-a_1/index.html", "Book A"),
        _make("https://books.toscrape.com/catalogue/book-b_2/index.html", "Book B"),
    ]
    deduped = dedupe_by_url(records)
    assert len(deduped) == 2
