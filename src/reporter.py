"""Run report: a few honest numbers written at the end of every run."""

from __future__ import annotations

import json
import time
from dataclasses import asdict, dataclass, field
from pathlib import Path


@dataclass
class RunReport:
    start_time: str
    catalogue_pages: int = 0
    discovered_urls: int = 0
    unique_urls: int = 0
    detail_pages_attempted: int = 0
    pages_fetched: int = 0
    cache_hits: int = 0
    valid_records: int = 0
    invalid_records: int = 0
    failed_pages: int = 0
    retries: int = 0
    _start_perf: float = field(default_factory=time.perf_counter, repr=False, compare=False)

    def finalize(self, path: Path) -> dict:
        duration_seconds = round(time.perf_counter() - self._start_perf, 3)
        payload = asdict(self)
        payload.pop("_start_perf", None)
        payload["duration_seconds"] = duration_seconds
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
        return payload
