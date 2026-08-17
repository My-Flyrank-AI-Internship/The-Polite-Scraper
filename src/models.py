"""Pydantic schema for the finished, validated book record.

This is the "recipe" every scraped-and-normalized book must match before it
is allowed into output/books.json. Anything that doesn't match goes to
output/errors.json instead.
"""

from typing import Optional

from pydantic import BaseModel, HttpUrl, field_validator


class BookRecord(BaseModel):
    """A single validated, normalized book record."""

    title: str
    product_url: HttpUrl  # canonical identity of the record
    price_text: str  # raw value, kept for provenance ("£51.77")
    price_gbp: float  # normalized numeric value (51.77)
    availability_text: str
    rating_text: str
    description: Optional[str] = None
    source_page: HttpUrl
    fetched_at: str  # ISO-8601 timestamp string

    @field_validator("title", "price_text", "availability_text", "rating_text")
    @classmethod
    def not_blank(cls, value: str) -> str:
        if not value or not value.strip():
            raise ValueError("field must not be blank")
        return value

    @field_validator("product_url", "source_page")
    @classmethod
    def must_be_https(cls, value):
        if str(value).startswith("http://"):
            raise ValueError("URL must be HTTPS")
        return value

    @field_validator("price_gbp")
    @classmethod
    def price_must_be_positive(cls, value: float) -> float:
        if value < 0:
            raise ValueError("price_gbp must not be negative")
        return value


class RawBookRecord(BaseModel):
    """The eight raw fields extracted directly from a detail page, before
    normalization. Deliberately permissive (str, not HttpUrl) since raw HTML
    is untrusted and normalization/validation happens in later stages.
    """

    title: str
    product_url: str
    price_text: str
    availability_text: str
    rating_text: str
    description: Optional[str] = None
    source_page: str
    fetched_at: str
