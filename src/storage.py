"""Idempotent storage.

Records are deduplicated and upserted by canonical product_url, and the
output files are deterministically rebuilt on every run (not blindly
appended to), so running the scraper twice never doubles the record count.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import List

from src.models import BookRecord


def dedupe_by_url(records: List[BookRecord]) -> List[BookRecord]:
    """Keep only one record per canonical product_url (first one wins)."""
    seen = {}
    for record in records:
        key = str(record.product_url)
        if key not in seen:
            seen[key] = record
    return list(seen.values())


def write_books_json(records: List[BookRecord], path: Path) -> int:
    """Rebuild books.json from scratch with the deduplicated, sorted records.

    Returns the number of records written.
    """
    deduped = dedupe_by_url(records)
    deduped.sort(key=lambda r: str(r.product_url))
    payload = [json.loads(r.model_dump_json()) for r in deduped]
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    return len(deduped)


def write_errors_json(errors: List[dict], path: Path) -> int:
    """Rebuild errors.json from scratch. Returns the number of errors written."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(errors, indent=2, ensure_ascii=False), encoding="utf-8")
    return len(errors)
