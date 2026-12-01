import json
import logging
import re
from pathlib import Path
import pandas as pd

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s - %(message)s"
)
logger = logging.getLogger("RemoteOKCleaner")

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
RAW_INPUT_PATH = DATA_DIR / "raw_jobs.json"
CLEAN_OUTPUT_PATH = DATA_DIR / "clean_jobs.csv"


def normalize_whitespace(text) -> str | None:
    """Removes extra whitespace, newlines, and non-printable characters."""
    if pd.isna(text) or text is None:
        return None
    cleaned = re.sub(r"\s+", " ", str(text)).strip()
    return cleaned if cleaned else None


def clean_location(loc) -> str:
    """Strips emojis/symbols from location string and fills missing values with 'Worldwide'."""
    if pd.isna(loc) or not loc:
        return "Worldwide"
    cleaned = re.sub(r"[^\w\s,\-\(\)\.]", "", str(loc))
    cleaned = re.sub(r"\s+", " ", cleaned).strip(" ,-")
    return cleaned if cleaned else "Worldwide"


def parse_salary_range(salary_str) -> tuple[float | None, float | None]:
    """
    Parses salary strings like '$80k - $120k' or '$95,000 - $130,000'
    into numeric (salary_min, salary_max) in USD.
    """
    if pd.isna(salary_str) or not salary_str:
        return None, None

    text = str(salary_str).lower().replace(",", "")
    matches = re.findall(r"\$?\s*(\d+(?:\.\d+)?)\s*(k)?", text)
    values = []

    for num_str, k_suffix in matches:
        val = float(num_str)
        if k_suffix == "k":
            val *= 1000.0
        if val >= 5000:
            values.append(val)

    if not values:
        return None, None
    if len(values) == 1:
        return values[0], values[0]
    return min(values[0], values[1]), max(values[0], values[1])


def clean_jobs_data() -> pd.DataFrame:
    """Loads raw JSON data, cleans and normalizes fields, and saves clean CSV."""
    if not RAW_INPUT_PATH.exists():
        raise FileNotFoundError(f"Raw data file not found: {RAW_INPUT_PATH}")

    with open(RAW_INPUT_PATH, "r", encoding="utf-8") as f:
        raw_records = json.load(f)

    df = pd.DataFrame(raw_records)
    logger.info(f"Loaded {len(df)} raw records.")

    df = df.dropna(subset=["job_id", "title", "company"]).copy()

    df["job_id"] = df["job_id"].astype(str).str.strip()
    df = df[df["job_id"].str.isdigit()]
    df["job_id"] = df["job_id"].astype(int)

    before_dedup = len(df)
    df = df.drop_duplicates(subset=["job_id"], keep="first")
    logger.info(f"Removed {before_dedup - len(df)} duplicate records.")

    df["title"] = df["title"].apply(normalize_whitespace)
    df["company"] = df["company"].apply(normalize_whitespace)
    df["location"] = df["location_raw"].apply(clean_location)

    parsed_salaries = df["salary_raw"].apply(parse_salary_range)
    df["salary_min"] = [s[0] for s in parsed_salaries]
    df["salary_max"] = [s[1] for s in parsed_salaries]

    df["tags"] = df["tags"].apply(
        lambda t: ", ".join(sorted(set(tag.lower().strip() for tag in t if tag.strip())))
        if isinstance(t, list) and len(t) > 0
        else "untagged"
    )

    df["posted_at"] = pd.to_datetime(df["posted_at"], errors="coerce", utc=True)
    df["posted_at"] = df["posted_at"].dt.strftime("%Y-%m-%d %H:%M:%S").fillna("Unknown")

    df["job_url"] = df["job_url"].fillna("").apply(
        lambda u: f"https://remoteok.com{u}" if u.startswith("/") else u
    )

    final_cols = [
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
    df_clean = df[final_cols].reset_index(drop=True)

    logger.info(f"Cleaned dataset size: {len(df_clean)} records.")
    if len(df_clean) < 200:
        raise ValueError(
            f"Dataset has only {len(df_clean)} records after cleaning, "
            "which is below the required minimum of 200!"
        )

    DATA_DIR.mkdir(parents=True, exist_ok=True)
    df_clean.to_csv(CLEAN_OUTPUT_PATH, index=False, encoding="utf-8")
    logger.info(f"Saved cleaned dataset to {CLEAN_OUTPUT_PATH}")
    return df_clean


if __name__ == "__main__":
    clean_jobs_data()