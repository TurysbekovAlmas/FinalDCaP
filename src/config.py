import os
from pathlib import Path

PROJECT_DIR = Path(__file__).resolve().parents[1]
DATA_DIR = Path(os.environ.get("PIPELINE_DATA_DIR", PROJECT_DIR / "data"))
SCHEMA_PATH = PROJECT_DIR / "sql" / "schema.sql"

RAW_PATH = DATA_DIR / "raw.json"
CLEAN_PATH = DATA_DIR / "clean.csv"
DB_PATH = DATA_DIR / "output.db"

MIN_RECORDS = 200
