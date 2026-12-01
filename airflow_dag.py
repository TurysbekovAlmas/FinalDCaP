import logging
import sys
from datetime import datetime, timedelta
from pathlib import Path

from airflow import DAG
from airflow.operators.python import PythonOperator

PROJECT_DIR = Path(__file__).resolve().parent
if str(PROJECT_DIR) not in sys.path:
    sys.path.insert(0, str(PROJECT_DIR))

logger = logging.getLogger(__name__)


def scrape_task():
    from src import config
    from src.scraper import scrape

    logger.info("Step 1/3: scraping started")
    count = scrape(config.RAW_PATH)
    logger.info("Step 1/3: scraping finished, %d raw records", count)


def clean_task():
    from src import config
    from src.cleaner import clean

    logger.info("Step 2/3: cleaning started")
    count = clean(config.RAW_PATH, config.CLEAN_PATH)
    logger.info("Step 2/3: cleaning finished, %d clean records", count)


def load_task(run_id):
    from src import config
    from src.loader import load

    logger.info("Step 3/3: loading started, run_id=%s", run_id)
    count = load(config.CLEAN_PATH, config.DB_PATH, run_id)
    logger.info("Step 3/3: loading finished, %d rows stored for this run", count)
    logger.info("Pipeline completed successfully")


default_args = {
    "owner": "student",
    "retries": 2,
    "retry_delay": timedelta(minutes=2),
    "execution_timeout": timedelta(minutes=30),
}

with DAG(
    dag_id="webscraper_products_pipeline",
    description="Scrape products, clean them and load into SQLite",
    default_args=default_args,
    start_date=datetime(2025, 1, 1),
    schedule="@daily",
    catchup=False,
    max_active_runs=1,
    tags=["scraping", "sqlite"],
) as dag:
    scrape = PythonOperator(task_id="scrape", python_callable=scrape_task)
    clean = PythonOperator(task_id="clean", python_callable=clean_task)
    load = PythonOperator(
        task_id="load",
        python_callable=load_task,
        op_kwargs={"run_id": "{{ run_id }}"},
    )

    scrape >> clean >> load
