import logging
from datetime import datetime, timezone

from src import config
from src.cleaner import clean
from src.loader import load
from src.scraper import scrape


def main():
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    run_id = datetime.now(timezone.utc).strftime("manual_%Y%m%dT%H%M%S")
    scrape(config.RAW_PATH)
    clean(config.RAW_PATH, config.CLEAN_PATH)
    load(config.CLEAN_PATH, config.DB_PATH, run_id)


if __name__ == "__main__":
    main()
