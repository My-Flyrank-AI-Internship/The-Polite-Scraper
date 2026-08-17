"""HTML parsing for Books to Scrape.

Treats HTML as untrusted input: every lookup is defensive (missing elements
return None / empty rather than raising), so one malformed page can never
crash the whole run.
"""

from __future__ import annotations

from typing import List, Optional
from urllib.parse import urljoin

from bs4 import BeautifulSoup


def extract_book_links(html: str, page_url: str) -> List[str]:
    """Return absolute URLs to every book detail page linked from a catalogue page."""
    soup = BeautifulSoup(html, "html.parser")
    links: List[str] = []
    for article in soup.select("article.product_pod"):
        anchor = article.select_one("h3 a")
        if anchor and anchor.get("href"):
            links.append(urljoin(page_url, anchor["href"]))
    return links


def extract_next_page_url(html: str, page_url: str) -> Optional[str]:
    """Return the absolute URL of the catalogue's own 'next' link, if any."""
    soup = BeautifulSoup(html, "html.parser")
    next_link = soup.select_one("li.next a")
    if next_link and next_link.get("href"):
        return urljoin(page_url, next_link["href"])
    return None


def _text_or_none(el) -> Optional[str]:
    if el is None:
        return None
    text = el.get_text(strip=True)
    return text if text else None


RATING_WORDS = {"One", "Two", "Three", "Four", "Five"}


def extract_book_detail(html: str, product_url: str, source_page: str, fetched_at: str) -> dict:
    """Extract the eight raw fields from a book detail page.

    Selectors target the product area (div.product_main / table.table-striped)
    rather than "first price-looking text on the page", so the extraction
    stays correct even if the page grows additional prices elsewhere.
    """
    soup = BeautifulSoup(html, "html.parser")
    product_main = soup.select_one("div.product_main")

    title = None
    if product_main is not None:
        h1 = product_main.select_one("h1")
        title = _text_or_none(h1)
    if title is None:
        # Defensive fallback if the page structure is unexpected.
        h1 = soup.select_one("h1")
        title = _text_or_none(h1) or ""

    price_text = None
    rating_text = None
    if product_main is not None:
        price_el = product_main.select_one("p.price_color")
        price_text = _text_or_none(price_el)

        rating_el = product_main.select_one("p.star-rating")
        if rating_el is not None:
            classes = rating_el.get("class", [])
            rating_text = next((c for c in classes if c in RATING_WORDS), None)
    price_text = price_text or ""
    rating_text = rating_text or ""

    availability_el = soup.select_one("p.instock.availability")
    availability_text = _text_or_none(availability_el) or ""

    description = None
    desc_heading = soup.select_one("#product_description")
    if desc_heading is not None:
        desc_p = desc_heading.find_next_sibling("p")
        description = _text_or_none(desc_p)
    # If there is no #product_description heading at all, the book genuinely
    # has no description on this page -> description stays None. Never invent
    # text that wasn't present.

    return {
        "title": title,
        "product_url": product_url,
        "price_text": price_text,
        "availability_text": availability_text,
        "rating_text": rating_text,
        "description": description,
        "source_page": source_page,
        "fetched_at": fetched_at,
    }
