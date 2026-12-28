import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

ROOT = Path(__file__).parent
SEED_DIR = Path(os.getenv("SEED_DIR", ROOT / "seed_data"))
DB_PATH = SEED_DIR / "company.db"
INDEX_DIR = Path(os.getenv("INDEX_DIR", ROOT / ".index"))

REFERENCE_DATE = "2026-12-28T12:00:00Z"

MAX_ROWS = 100
SQL_TIMEOUT_S = 3.0
SQL_RETRIES = 2
TOP_K = 6
MAX_UPLOAD_BYTES = 5 * 1024 * 1024
