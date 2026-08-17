"""Polite HTTP fetching layer.

Every real network request goes through here so the politeness rules
(user-agent, timeout, delay, status check, limited retry) live in exactly
one place. Development should read from cache/ whenever possible.
"""

from __future__ import annotations

import hashlib
import logging
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

import requests

from src import config

logger = logging.getLogger("scraper.fetcher")

_HEADERS = {"User-Agent": config.USER_AGENT}


class FetchError(Exception):
    """Raised when a page could not be fetched and should not be retried."""

    def __init__(self, message: str, status_code: Optional[int] = None, retryable: bool = False):
        super().__init__(message)
        self.status_code = status_code
        self.retryable = retryable


@dataclass
class FetchResult:
    url: str
    html: str
    from_cache: bool
    size_bytes: int


def _cache_path_for(url: str, cache_dir: Path) -> Path:
    """Deterministic cache filename for a given URL.

    Uses a short hash so any URL (catalogue or detail page) gets a stable,
    filesystem-safe filename without manual string concatenation of the URL
    itself.
    """
    digest = hashlib.sha1(url.encode("utf-8")).hexdigest()[:16]
    return cache_dir / f"{digest}.html"


def fetch(
    url: str,
    cache_dir: Path = config.CACHE_DIR,
    cache_filename: Optional[str] = None,
    use_cache: bool = True,
) -> FetchResult:
    """Fetch a URL politely, using the cache when available.

    Args:
        url: absolute URL to fetch.
        cache_dir: directory to read/write cached HTML.
        cache_filename: optional explicit filename (used for the well-known
            cache/catalogue-page-1.html requirement); otherwise a stable
            hash-based filename is derived from the URL.
        use_cache: if False, always makes a real request (still writes cache).

    Returns:
        FetchResult with the HTML content and whether it came from cache.

    Raises:
        FetchError: on non-200 status, with .retryable set appropriately.
    """
    cache_dir.mkdir(parents=True, exist_ok=True)
    path = cache_dir / cache_filename if cache_filename else _cache_path_for(url, cache_dir)

    if use_cache and path.exists():
        html = path.read_text(encoding="utf-8")
        logger.info("CACHE HIT %s (%d bytes) -> %s", url, len(html.encode("utf-8")), path.name)
        return FetchResult(url=url, html=html, from_cache=True, size_bytes=len(html.encode("utf-8")))

    # Real network request: politeness rules apply.
    time.sleep(config.MIN_DELAY_SECONDS)
    try:
        response = requests.get(url, headers=_HEADERS, timeout=config.REQUEST_TIMEOUT_SECONDS)
    except requests.exceptions.Timeout as exc:
        raise FetchError(f"timeout fetching {url}", retryable=True) from exc
    except requests.exceptions.RequestException as exc:
        raise FetchError(f"request error fetching {url}: {exc}", retryable=True) from exc

    if response.status_code != 200:
        retryable = response.status_code in config.RETRYABLE_STATUS_CODES
        raise FetchError(
            f"HTTP {response.status_code} fetching {url}",
            status_code=response.status_code,
            retryable=retryable,
        )

    html = response.text
    path.write_text(html, encoding="utf-8")
    logger.info("FETCH %s (%d bytes) -> %s", url, len(html.encode("utf-8")), path.name)
    return FetchResult(url=url, html=html, from_cache=False, size_bytes=len(html.encode("utf-8")))


def fetch_with_retry(
    url: str,
    cache_dir: Path = config.CACHE_DIR,
    cache_filename: Optional[str] = None,
    use_cache: bool = True,
) -> FetchResult:
    """Fetch with the assignment's retry policy:

    - timeouts and 5xx: wait, retry once
    - 403/404: never retry
    """
    attempt = 0
    last_error: Optional[FetchError] = None
    while attempt <= config.MAX_RETRIES:
        try:
            return fetch(url, cache_dir=cache_dir, cache_filename=cache_filename, use_cache=use_cache)
        except FetchError as exc:
            last_error = exc
            if not exc.retryable or attempt == config.MAX_RETRIES:
                raise
            logger.warning("RETRY %s after error: %s", url, exc)
            time.sleep(config.RETRY_WAIT_SECONDS)
            attempt += 1
    # Unreachable, but keeps type checkers happy.
    raise last_error  # pragma: no cover
