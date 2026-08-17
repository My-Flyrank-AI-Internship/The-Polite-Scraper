"""The Polite Scraper — orchestrator.

Run:
    python -m src.main
    python -m src.main --test-failure   # adds one deliberately fake URL
"""

from __future__ import annotations

import argparse
import logging
from datetime import datetime, timezone

from src import config
from src.fetcher import FetchError, fetch_with_retry
from src.parser import extract_book_detail, extract_book_links, extract_next_page_url
from src.reporter import RunReport
from src.storage import write_books_json, write_errors_json
from src.validator import build_and_validate

logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
logger = logging.getLogger("scraper.main")


def _now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def discover_catalogue_urls(report: RunReport) -> list[str]:
    """Walk the catalogue's own 'next' links for up to MAX_CATALOGUE_PAGES pages."""
    urls: list[str] = []
    page_url = config.CATALOGUE_START_URL
    page_num = 1

    while page_url and page_num <= config.MAX_CATALOGUE_PAGES:
        cache_name = f"catalogue-page-{page_num}.html"
        result = fetch_with_retry(page_url, cache_filename=cache_name)
        if result.from_cache:
            report.cache_hits += 1
        else:
            report.pages_fetched += 1
        report.catalogue_pages += 1

        links = extract_book_links(result.html, page_url)
        urls.extend(links)
        logger.info("page %d: %d book links found", page_num, len(links))

        next_url = extract_next_page_url(result.html, page_url)
        page_url = next_url
        page_num += 1

    return urls


def process_detail_page(url: str, source_page: str, report: RunReport) -> tuple[dict | None, dict | None]:
    """Fetch + extract + normalize + validate one detail page.

    Returns (valid_record_dict, error_dict) — exactly one will be non-None,
    OR both are None if the page failed to fetch (counted separately as a
    failed page, not a validation error).
    """
    report.detail_pages_attempted += 1
    try:
        result = fetch_with_retry(url)
    except FetchError as exc:
        logger.warning("FAILED PAGE %s (%s)", url, exc)
        report.failed_pages += 1
        return None, None

    if result.from_cache:
        report.cache_hits += 1
    else:
        report.pages_fetched += 1

    raw = extract_book_detail(result.html, product_url=url, source_page=source_page, fetched_at=_now_iso())
    record, error = build_and_validate(raw)
    if record is not None:
        report.valid_records += 1
        return record, None
    report.invalid_records += 1
    return None, error


def run(test_failure: bool = False) -> dict:
    report = RunReport(start_time=_now_iso())

    logger.info("=== Stage 2: discover catalogue pages ===")
    discovered_urls = discover_catalogue_urls(report)
    unique_urls = list(dict.fromkeys(discovered_urls))  # de-dupe, preserve order
    report.discovered_urls = len(discovered_urls)
    report.unique_urls = len(unique_urls)
    logger.info(
        "catalogue_pages=%d discovered=%d unique_urls=%d",
        report.catalogue_pages,
        report.discovered_urls,
        report.unique_urls,
    )

    if test_failure:
        unique_urls = unique_urls + [config.FAKE_BROKEN_URL]
        logger.info("TEST MODE: appended one deliberately broken URL")

    logger.info("=== Stage 3-4: extract, normalize, validate ===")
    records = []
    errors = []
    for url in unique_urls:
        record, error = process_detail_page(url, source_page=config.CATALOGUE_START_URL, report=report)
        if record is not None:
            records.append(record)
        elif error is not None:
            errors.append(error)
        # if both None -> failed fetch, already counted in report.failed_pages

    logger.info("detail_pages=%d", report.detail_pages_attempted)

    logger.info("=== Stage 5: store ===")
    written = write_books_json(records, config.BOOKS_JSON_PATH)
    write_errors_json(errors, config.ERRORS_JSON_PATH)
    logger.info("wrote %d valid unique records to %s", written, config.BOOKS_JSON_PATH)

    summary = report.finalize(config.RUN_REPORT_PATH)
    logger.info("=== Run report ===")
    logger.info(summary)
    return summary


def main() -> None:
    parser = argparse.ArgumentParser(description="The Polite Scraper (FlyRank A9)")
    parser.add_argument(
        "--test-failure",
        action="store_true",
        help="Append one deliberately fake/broken URL to test failure handling (no real site impact).",
    )
    args = parser.parse_args()
    run(test_failure=args.test_failure)


if __name__ == "__main__":
    main()
