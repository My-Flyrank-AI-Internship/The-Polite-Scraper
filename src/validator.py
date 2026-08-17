"""Validation: raw record -> normalized + schema-checked BookRecord.

Every record must pass through here. Anything that fails is returned as an
error dict (never raises out to the caller), so one bad record can never
abort the run.
"""

from __future__ import annotations

from typing import Optional, Tuple

from pydantic import ValidationError

from src.models import BookRecord
from src.normalizer import normalize_price


def build_and_validate(raw: dict) -> Tuple[Optional[BookRecord], Optional[dict]]:
    """Normalize + validate one raw record.

    Returns (BookRecord, None) on success, or (None, error_dict) on failure.
    """
    price_gbp = normalize_price(raw.get("price_text", ""))
    if price_gbp is None:
        return None, {
            "product_url": raw.get("product_url"),
            "reason": f"could not parse a numeric price from price_text={raw.get('price_text')!r}",
        }

    candidate = dict(raw)
    candidate["price_gbp"] = price_gbp

    try:
        record = BookRecord(**candidate)
    except ValidationError as exc:
        return None, {
            "product_url": raw.get("product_url"),
            "reason": str(exc),
        }

    return record, None
