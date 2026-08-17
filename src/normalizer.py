"""Normalization helpers: turn raw scraped text into clean values."""

from __future__ import annotations

import re
from typing import Optional

_PRICE_RE = re.compile(r"[\d]+\.?\d*")


def normalize_price(price_text: str) -> Optional[float]:
    """Turn a raw price string like '£51.77' into 51.77.

    Returns None if no numeric value could be found (caller decides whether
    that makes the record invalid).
    """
    if not price_text:
        return None
    match = _PRICE_RE.search(price_text.replace(",", ""))
    if not match:
        return None
    try:
        return float(match.group())
    except ValueError:
        return None
