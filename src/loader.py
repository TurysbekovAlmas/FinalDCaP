import logging
import sqlite3
from pathlib import Path
import pandas as pd

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s - %(message)s"
)
logger = logging.getLogger("RemoteOKLoader")

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
CLEAN_INPUT_PATH = DATA_DIR / "clean_jobs.csv"
DB_PATH = DATA_DIR / "output.db"
SCHEMA_PATH = BASE_DIR / "schema.sql"


def load_to_sqlite() -> int:
    """Creates SQLite3 table from schema.sql and inserts cleaned records."""
    if not CLEAN_INPUT_PATH.exists():
        raise FileNotFoundError(f"Cleaned CSV not found: {CLEAN_INPUT_PATH}")
    if not SCHEMA_PATH.exists():
        raise FileNotFoundError(f"Schema SQL file not found: {SCHEMA_PATH}")

    df = pd.read_csv(CLEAN_INPUT_PATH)
    logger.info(f"Read {len(df)} cleaned records from {CLEAN_INPUT_PATH}")

    df["salary_min"] = df["salary_min"].where(pd.notnull(df["salary_min"]), None)
    df["salary_max"] = df["salary_max"].where(pd.notnull(df["salary_max"]), None)

    schema_sql = SCHEMA_PATH.read_text(encoding="utf-8")

    DATA_DIR.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(DB_PATH) as conn:
        cursor = conn.cursor()
        cursor.executescript(schema_sql)
        logger.info("Executed schema.sql successfully.")

        insert_query = """
            INSERT OR REPLACE INTO remote_jobs (
                job_id, title, company, location, salary_min, salary_max, tags, posted_at, job_url
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """

        records = list(
            df[
                [
                    "job_id",
                    "title",
                    "company",
                    "location",
                    "salary_min",
                    "salary_max",
                    "tags",
                    "posted_at",
                    "job_url",
                ]
            ].itertuples(index=False, name=None)
        )

        cursor.executemany(insert_query, records)
        conn.commit()

        cursor.execute("SELECT COUNT(*) FROM remote_jobs")
        total_in_db = cursor.fetchone()[0]

    logger.info(f"Inserted/updated {len(records)} rows. Total rows in remote_jobs table: {total_in_db}")
    return total_in_db


if __name__ == "__main__":
    load_to_sqlite()