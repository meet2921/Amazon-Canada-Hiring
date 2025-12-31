# config/settings.py
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[2]

AMAZON_JOBS_URL = (
    "https://www.amazon.jobs/en/search"
    "?loc_query=Canada&country=CAN"
)

SCRAPE_INTERVAL_MINUTES = 60


DATA_DIR = ROOT_DIR / "data"
DATA_DIR.mkdir(exist_ok=True)
DB_PATH = DATA_DIR / "amazon_jobs.db"

SCROLL_COUNT = 6
PAGE_LOAD_WAIT = 5
