from pathlib import Path
from urllib.parse import urljoin

from src.parser import extract_book_links, extract_next_page_url

FIXTURES = Path(__file__).parent / "fixtures"


def _load(name: str) -> str:
    return (FIXTURES / name).read_text(encoding="utf-8")


def test_relative_book_links_become_absolute():
    html = _load("catalogue_page.html")
    page_url = "https://books.toscrape.com/catalogue/page-1.html"
    links = extract_book_links(html, page_url)
    assert links == [
        urljoin(page_url, "a-light-in-the-attic_1000/index.html"),
        urljoin(page_url, "tipping-the-velvet_999/index.html"),
    ]
    assert all(link.startswith("https://") for link in links)


def test_next_link_resolved_to_absolute_url():
    html = _load("catalogue_page.html")
    page_url = "https://books.toscrape.com/catalogue/page-1.html"
    next_url = extract_next_page_url(html, page_url)
    assert next_url == "https://books.toscrape.com/catalogue/page-2.html"


def test_missing_next_link_returns_none():
    html = "<html><body><ol class='row'></ol></body></html>"
    assert extract_next_page_url(html, "https://books.toscrape.com/catalogue/page-3.html") is None
