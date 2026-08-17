from pathlib import Path

from src.parser import extract_book_detail

FIXTURES = Path(__file__).parent / "fixtures"


def _load(name: str) -> str:
    return (FIXTURES / name).read_text(encoding="utf-8")


def test_full_detail_page_extracts_all_eight_fields():
    html = _load("detail_page_full.html")
    record = extract_book_detail(
        html,
        product_url="https://books.toscrape.com/catalogue/a-light-in-the-attic_1000/index.html",
        source_page="https://books.toscrape.com/catalogue/page-1.html",
        fetched_at="2026-08-06T10:00:00Z",
    )
    assert set(record.keys()) == {
        "title",
        "product_url",
        "price_text",
        "availability_text",
        "rating_text",
        "description",
        "source_page",
        "fetched_at",
    }
    assert record["title"] == "A Light in the Attic"
    assert record["price_text"] == "\xa351.77"
    assert record["rating_text"] == "Three"
    assert "In stock" in record["availability_text"]
    assert record["description"] is not None
    assert "Shel Silverstein" in record["description"]


def test_missing_description_becomes_none_not_invented_text():
    html = _load("missing_description.html")
    record = extract_book_detail(
        html,
        product_url="https://books.toscrape.com/catalogue/no-description_1/index.html",
        source_page="https://books.toscrape.com/catalogue/page-1.html",
        fetched_at="2026-08-06T10:00:00Z",
    )
    assert record["description"] is None
    assert record["title"] == "A Book Without A Description"
    assert record["rating_text"] == "Four"


def test_malformed_html_does_not_crash_the_parser():
    html = _load("malformed.html")
    # Must not raise, even though the HTML is missing closing tags throughout.
    record = extract_book_detail(
        html,
        product_url="https://books.toscrape.com/catalogue/broken_1/index.html",
        source_page="https://books.toscrape.com/catalogue/page-1.html",
        fetched_at="2026-08-06T10:00:00Z",
    )
    assert isinstance(record, dict)
    assert record["product_url"] == "https://books.toscrape.com/catalogue/broken_1/index.html"
    # BeautifulSoup's forgiving parser should still recover the title text.
    assert "Unclosed Tags" in record["title"]
