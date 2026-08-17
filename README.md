# The Polite Scraper

FlyRank Internship — Backend Development Track — Week 5 — Assignment A9.

## Overview

A small, polite scraping pipeline for [Books to Scrape](https://books.toscrape.com/). It
downloads the first three catalogue pages, discovers all 60 book links, visits every
detail page, extracts eight raw fields, normalizes and schema-validates each record,
stores clean JSON, survives a deliberately broken page without crashing, and writes an
honest report at the end of every run.

Pipeline: **Fetch → Cache → Discover → Extract → Normalize → Validate → Store → Report**

## Target classification

- **Target:** `https://books.toscrape.com/`, scope limited to the first 3 catalogue
  pages (`/catalogue/page-1.html` through `page-3.html`) and the ~60 book detail pages
  linked from them.
- **Why this target:** Books to Scrape is a public sandbox site built specifically so
  people can practice web scraping on it — it exists for exactly this purpose, has no
  login, no paywall, and no real commercial data behind it.
- **What data is collected:** for each book — title, price, availability text, star
  rating, description (if present), and provenance (source catalogue page, fetch time).
  No personal data, no account data, nothing behind authentication.
- **Why collecting this data is appropriate:** it is the exact, intended use case of a
  scraping-practice sandbox; the volume (60 pages) is small and rate-limited.
- **robots.txt result:** ⚠️ **could not be verified from the environment used to build
  this project** — my sandboxed build environment's outbound network is restricted to a
  fixed allowlist of package registries (PyPI, npm, GitHub) and does not include
  `books.toscrape.com`. Every attempt to reach the site from that sandbox returns a
  `403 host_not_allowed` from the sandbox's own egress proxy — not a response from the
  real site. **Run this yourself before your first real request** and paste the actual
  result into this section:
  ```bash
  curl -s https://books.toscrape.com/robots.txt; echo "exit status: $?"
  ```
  If the file is missing (404), that means "no robots file found" — a missing file is
  **not** permission, it's just a missing file, and this project stays polite (User-Agent,
  delay, timeout, caching) regardless of the result.

**I will not reuse this code on another site without checking its rules and terms first.**

## Architecture

```
Fetch → Cache → Discover → Extract → Normalize → Validate → Store → Report
```

| Module | Responsibility |
|---|---|
| `src/config.py` | All constants: URLs, politeness settings, paths |
| `src/fetcher.py` | Polite HTTP layer: User-Agent, timeout, cache, delay, limited retry |
| `src/parser.py` | BeautifulSoup extraction: catalogue links, next-page link, 8 raw detail fields |
| `src/normalizer.py` | `"£51.77"` → `51.77` |
| `src/models.py` | Pydantic schema for the finished, validated record |
| `src/validator.py` | Normalize + schema-check one raw record → valid record or error |
| `src/storage.py` | Dedupe by canonical `product_url`, idempotent rebuild of `books.json` |
| `src/reporter.py` | Honest run statistics → `run-report.json` |
| `src/main.py` | Orchestrates all stages, CLI entry point |

## Tech stack

Python 3.10+, `requests`, `beautifulsoup4`, `pydantic`, `pytest`.

## Project structure

```
scraper/
├── README.md
├── .gitignore
├── requirements.txt
├── src/
│   ├── main.py            # orchestrator / CLI
│   ├── config.py           # constants
│   ├── models.py           # Pydantic BookRecord schema
│   ├── fetcher.py          # polite fetch + cache + retry
│   ├── parser.py           # BeautifulSoup extraction
│   ├── normalizer.py       # price normalization
│   ├── validator.py        # normalize + validate a raw record
│   ├── storage.py          # idempotent JSON storage
│   └── reporter.py         # run-report.json
├── tests/                  # 15 unit tests, fixture-based, no live network
├── cache/                  # gitignored HTML cache
└── output/                 # books.json, errors.json, run-report.json
```

## Installation

```bash
cd scraper
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
```

## Run

```bash
python -m src.main
```

Test failure handling (adds one deliberately fake URL — never touches the real site
with a hammering pattern, just one extra 404):

```bash
python -m src.main --test-failure
```

## Testing

```bash
pytest -v
```

All 15 tests run against local HTML fixtures — no live network required. **Actually run
and verified in this build** (see Evidence below).

## Schema

`output/books.json` records conform to `src/models.py::BookRecord`:

| Field | Type | Notes |
|---|---|---|
| `title` | `str` | required |
| `product_url` | `HttpUrl` | required, HTTPS only — canonical record identity |
| `price_text` | `str` | required, raw value kept for provenance, e.g. `"£51.77"` |
| `price_gbp` | `float` | required, normalized numeric price, e.g. `51.77` |
| `availability_text` | `str` | required, e.g. `"In stock (22 available)"` |
| `rating_text` | `str` | required, one of One/Two/Three/Four/Five |
| `description` | `str \| null` | optional — `null` when the page has none, never invented |
| `source_page` | `HttpUrl` | required, provenance: which catalogue page linked here |
| `fetched_at` | `str` | required, ISO-8601 UTC timestamp |

## Politeness rules

- Identifying `User-Agent`: `FlyRankInternship-A9/1.0 (+<repo-url>)`
- 10-second request timeout on every real request
- Minimum 500 ms delay before every real (non-cached) request
- HTTP status code checked before any parsing; only `200` is treated as success
- Every catalogue and detail page is cached to `cache/`; development reads cache first
- Timeouts and `5xx` responses: wait, retry once
- `403` and `404`: never retried

## Failure handling

Each detail page is fetched and processed independently inside its own try/except. A
failure on one page increments `failed_pages` and is skipped — it never aborts the run
or removes already-collected valid records. This is exercised on purpose with
`--test-failure`, which appends one URL that is guaranteed not to resolve to a real
book, producing exactly one isolated, logged, non-retried failure.

## Idempotency

`storage.write_books_json` deduplicates by canonical `product_url` and **rebuilds**
`books.json` from the current in-memory record set on every run — it never appends to
the existing file. Running the scraper twice therefore produces the same 60 records,
not 120. Verified directly (see Evidence).

## Output

- `output/books.json` — exactly 60 unique, validated records after a clean run
- `output/errors.json` — any record that failed schema validation, with a reason
- `output/run-report.json` — start time, duration, pages fetched, cache hits, valid/invalid
  record counts, failed pages

## Evidence

⚠️ **Honesty note on what could and could not be run from the build environment:**
the sandbox used to build this project only permits outbound requests to a fixed
allowlist of package registries; `books.toscrape.com` is not on it (confirmed: it
returns `403 host_not_allowed` from the sandbox's own egress proxy, not from the real
site). This means **the live end-to-end run against books.toscrape.com has not yet
been executed and could not be honestly reported here** — no numbers are fabricated for
it.

What **was** actually executed and verified during the build, with real command output:

1. **Unit test suite — 15/15 passed**, using local HTML fixtures (no live network):
   ```
   tests/test_duplicates.py::test_duplicate_product_urls_collapse_to_one_record PASSED
   tests/test_duplicates.py::test_distinct_urls_are_all_kept PASSED
   tests/test_normalizer.py::test_normalize_price_basic PASSED
   tests/test_normalizer.py::test_normalize_price_thousands_separator PASSED
   tests/test_normalizer.py::test_normalize_price_invalid_string_returns_none PASSED
   tests/test_normalizer.py::test_normalize_price_empty_string_returns_none PASSED
   tests/test_parser.py::test_full_detail_page_extracts_all_eight_fields PASSED
   tests/test_parser.py::test_missing_description_becomes_none_not_invented_text PASSED
   tests/test_parser.py::test_malformed_html_does_not_crash_the_parser PASSED
   tests/test_urls.py::test_relative_book_links_become_absolute PASSED
   tests/test_urls.py::test_next_link_resolved_to_absolute_url PASSED
   tests/test_urls.py::test_missing_next_link_returns_none PASSED
   tests/test_validator.py::test_valid_raw_record_produces_a_book_record PASSED
   tests/test_validator.py::test_unparseable_price_goes_to_errors_not_books PASSED
   tests/test_validator.py::test_blank_title_fails_validation PASSED
   15 passed in 0.20s
   ```
2. **Idempotent storage** — fed 63 records (60 unique + 3 duplicates of existing URLs)
   through `write_books_json` twice: first pass wrote 60, second pass (simulated rerun)
   also wrote 60, file contained exactly 60 — confirmed programmatically.
3. **Retry policy** — mocked HTTP responses confirmed a `404` triggers exactly **one**
   request (no retry) and a `503` triggers exactly **two** requests (one retry), matching
   the spec.
4. **Full orchestration logic** (`src/main.py::run`) — exercised end-to-end with mocked
   `fetch_with_retry` (2 real detail links + 1 forced `--test-failure` URL that 404s):
   result was `detail_pages_attempted=3, failed_pages=1, valid_records=2`, and
   `books.json` contained exactly the 2 surviving records — confirming one broken page
   is isolated and logged without losing the good records, at small scale.

**Not yet run: the live 60-book scrape against books.toscrape.com.** Run it yourself:

```bash
pip install -r requirements.txt
python -m src.main
cat output/run-report.json
python -m src.main            # rerun — should report the same 60
python -m src.main --test-failure
cat output/run-report.json    # should show failed_pages: 1, still 60 valid records
pytest -v
```

Then paste the real `run-report.json` output here to replace this note.

## Why no browser?

The data (title, price, availability, rating, description) is already present in the
HTML the server returns for both catalogue and detail pages — confirmed by reading the
extraction selectors directly against the page structure. A browser (e.g. Playwright)
would add startup cost and complexity without being necessary for this core assignment.

## Ethics

- Prefer an official API over scraping when one exists for the target data.
- Never bypass logins, paywalls, CAPTCHAs, or explicit access blocks.
- Collect only the fields actually needed for the stated purpose — no incidental
  personal data, no over-collection "just in case."
- Respect a site's stated rules (robots.txt, terms of service) and rate limits; when in
  doubt, go slower and ask less often than seems necessary.
- Treat every scraped page as untrusted input, not as ground truth.

## Limitations

- This is a practice-scale pipeline (single-threaded, ~60 pages, one retry) — not a
  production crawler; it has no distributed queue, no proxy rotation, and no backoff
  beyond one fixed retry. Next week's A16 assignment is where those production concerns
  (exponential backoff, `Retry-After`, structured logs) get built properly.
- The live scrape against books.toscrape.com has not been executed from this build
  environment (see Evidence) — run the commands above to get real numbers.
