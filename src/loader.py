import logging
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

from src import config

logger = logging.getLogger(__name__)

INSERT_SQL = """
INSERT OR REPLACE INTO products (
    run_id, product_id, name, brand, category, subcategory, price,
    description, reviews_count, rating, url, scraped_at
) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
"""


def create_schema(connection):
    connection.executescript(Path(config.SCHEMA_PATH).read_text(encoding="utf-8"))
    connection.commit()


def load(clean_path, db_path, run_id):
    df = pd.read_csv(clean_path, keep_default_na=False)
    Path(db_path).parent.mkdir(parents=True, exist_ok=True)

    rows = [
        (
            run_id,
            int(r.product_id),
            r.name,
            r.brand,
            r.category,
            r.subcategory,
            float(r.price),
            r.description,
            int(r.reviews_count),
            int(r.rating),
            r.url,
            r.scraped_at,
        )
        for r in df.itertuples(index=False)
    ]

    connection = sqlite3.connect(db_path)
    try:
        create_schema(connection)
        with connection:
            connection.executemany(INSERT_SQL, rows)
            connection.execute(
                "INSERT OR REPLACE INTO pipeline_runs (run_id, finished_at, rows_loaded) VALUES (?, ?, ?)",
                (run_id, datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S"), len(rows)),
            )
        in_run = connection.execute(
            "SELECT COUNT(*) FROM products WHERE run_id = ?", (run_id,)
        ).fetchone()[0]
        total = connection.execute("SELECT COUNT(*) FROM products").fetchone()[0]
    finally:
        connection.close()

    logger.info("Run %s: inserted %d rows, %d rows stored for this run", run_id, len(rows), in_run)
    logger.info("Table products now holds %d rows in total (%s)", total, db_path)
    return in_run


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    load(config.CLEAN_PATH, config.DB_PATH, datetime.now(timezone.utc).strftime("manual_%Y%m%dT%H%M%S"))
