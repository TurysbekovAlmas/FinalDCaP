import json
import logging
from pathlib import Path

import pandas as pd

from src import config

logger = logging.getLogger(__name__)

TEXT_COLUMNS = ["name", "category", "subcategory", "description", "url"]


def normalize_text(series):
    return (
        series.astype("string")
        .str.replace(r"\s+", " ", regex=True)
        .str.strip()
        .replace("", pd.NA)
    )


def clean(raw_path, clean_path):
    raw_path = Path(raw_path)
    clean_path = Path(clean_path)

    with raw_path.open(encoding="utf-8") as handle:
        df = pd.DataFrame(json.load(handle))
    logger.info("Loaded %d raw records", len(df))

    for column in TEXT_COLUMNS:
        df[column] = normalize_text(df[column])

    df["category"] = df["category"].str.lower()
    df["subcategory"] = df["subcategory"].str.lower()

    df["product_id"] = pd.to_numeric(df["product_id"], errors="coerce")
    df["price"] = pd.to_numeric(
        df["price"].astype("string").str.replace(r"[^0-9.]", "", regex=True),
        errors="coerce",
    )
    df["reviews_count"] = pd.to_numeric(
        df["reviews_count"].astype("string").str.extract(r"(\d+)", expand=False),
        errors="coerce",
    )
    df["rating"] = pd.to_numeric(df["rating"], errors="coerce")

    before = len(df)
    df = df.dropna(subset=["product_id", "name", "price", "category", "subcategory", "url"])
    df = df[df["price"] > 0]
    logger.info("Dropped %d rows with missing or invalid key fields", before - len(df))

    df["reviews_count"] = df["reviews_count"].fillna(0)
    df["rating"] = df["rating"].fillna(0).clip(0, 5)
    df["description"] = df["description"].fillna("")

    df["product_id"] = df["product_id"].astype(int)
    df["reviews_count"] = df["reviews_count"].astype(int)
    df["rating"] = df["rating"].astype(int)
    df["price"] = df["price"].astype(float).round(2)

    df["brand"] = df["name"].str.split().str[0].str.title()

    before = len(df)
    df = df.drop_duplicates(subset="product_id", keep="first")
    logger.info("Removed %d duplicate products", before - len(df))

    columns = [
        "product_id", "name", "brand", "category", "subcategory", "price",
        "description", "reviews_count", "rating", "url", "scraped_at",
    ]
    df = df[columns].sort_values("product_id").reset_index(drop=True)

    clean_path.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(clean_path, index=False, encoding="utf-8")
    logger.info("Saved %d clean records to %s", len(df), clean_path)

    if len(df) < config.MIN_RECORDS:
        logger.warning(
            "Clean dataset has %d records, below the required minimum of %d",
            len(df), config.MIN_RECORDS,
        )
    return len(df)


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    clean(config.RAW_PATH, config.CLEAN_PATH)
