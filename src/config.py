"""Central configuration for the Polite Scraper (FlyRank A9)."""

from pathlib import Path

# --- Target -----------------------------------------------------------------
BASE_URL = "https://books.toscrape.com/"
CATALOGUE_START_URL = "https://books.toscrape.com/catalogue/page-1.html"
ROBOTS_URL = "https://books.toscrape.com/robots.txt"
MAX_CATALOGUE_PAGES = 3

# --- Politeness ---------------------------------------------------------------
# NOTE: replace REPO_URL with the actual public repo URL once known, then this
# constant is the single place that needs updating (README quotes it too).
REPO_URL = "https://github.com/code-withkrishna/flyrank-a9-polite-scraper"
USER_AGENT = f"FlyRankInternship-A9/1.0 (+{REPO_URL})"
REQUEST_TIMEOUT_SECONDS = 10
MIN_DELAY_SECONDS = 0.5
RETRYABLE_STATUS_CODES = {500, 502, 503, 504}
NON_RETRYABLE_STATUS_CODES = {403, 404}
MAX_RETRIES = 1
RETRY_WAIT_SECONDS = 1.0

# --- Paths --------------------------------------------------------------------
PROJECT_ROOT = Path(__file__).resolve().parent.parent
CACHE_DIR = PROJECT_ROOT / "cache"
OUTPUT_DIR = PROJECT_ROOT / "output"

BOOKS_JSON_PATH = OUTPUT_DIR / "books.json"
ERRORS_JSON_PATH = OUTPUT_DIR / "errors.json"
RUN_REPORT_PATH = OUTPUT_DIR / "run-report.json"

# --- Test / demo mode -----------------------------------------------------
# A single, clearly-fake URL used ONLY when --test-failure is passed on the
# command line. It is never fetched from the real site (it doesn't resolve to
# one), so it can never hammer books.toscrape.com.
FAKE_BROKEN_URL = "https://books.toscrape.com/catalogue/this-page-does-not-exist_99999/index.html"
