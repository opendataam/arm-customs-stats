from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = ROOT / "data"
CATALOG_DIR = DATA_DIR / "catalog"
RAW_DIR = DATA_DIR / "raw"
PAGES_DIR = RAW_DIR / "pages"
API_DIR = RAW_DIR / "api"
FILES_DIR = RAW_DIR / "files"
DUCKDB_PATH = DATA_DIR / "arm_customs_stats.duckdb"
SNAPSHOT_DIR = DATA_DIR / "snapshot"
PARQUET_DIR = SNAPSHOT_DIR / "parquet"
COMPRESSED_DUCKDB_PATH = SNAPSHOT_DIR / "arm_customs_stats.duckdb.zst"
SNAPSHOT_MANIFEST = SNAPSHOT_DIR / "manifest.json"
ZSTD_LEVEL = 22
DOCS_DIR = ROOT / "docs"

BASE_URL = "https://src.am"
PAGE_ID = 128
LANGS = ("hy", "ru", "en")
SITE_LANGS = {"hy": "am", "ru": "ru", "en": "en"}
USER_AGENT = "arm-customs-stats/0.1 (open data research; https://src.am/am/customStatisticsPage?id=128)"
HTTP_DELAY = 0.15
HTTP_TIMEOUT = 90
HTTP_RETRIES = 4
