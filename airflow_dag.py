import logging
import sys
from datetime import datetime, timedelta
from pathlib import Path
from airflow import DAG
from airflow.operators.python import PythonOperator

PROJECT_ROOT = Path("/opt/airflow")
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.scraper import scrape_remoteok
from src.cleaner import clean_jobs_data
from src.loader import load_to_sqlite

logger = logging.getLogger("airflow.task")

default_args = {
    "owner": "team_remoteok",
    "depends_on_past": False,
    "email_on_failure": False,
    "email_on_retry": False,
    "retries": 2,
    "retry_delay": timedelta(minutes=2),
}


def run_scraper(**context):
    logger.info("Starting Step 1: Scraping dynamic job listings from RemoteOK...")
    jobs = scrape_remoteok(target_count=260, max_scrolls=35)
    logger.info(f"Step 1 completed successfully. Extracted {len(jobs)} raw job postings.")
    return len(jobs)


def run_cleaner(**context):
    logger.info("Starting Step 2: Cleaning and normalizing scraped dataset...")
    df_clean = clean_jobs_data()
    logger.info(f"Step 2 completed successfully. Clean dataset contains {len(df_clean)} records.")
    return len(df_clean)


def run_loader(**context):
    logger.info("Starting Step 3: Loading cleaned dataset into SQLite3 database...")
    total_rows = load_to_sqlite()
    logger.info(f"Step 3 completed successfully. Total rows in SQLite table 'remote_jobs': {total_rows}.")
    return total_rows


with DAG(
    dag_id="remoteok_etl_pipeline",
    default_args=default_args,
    description="Daily ETL pipeline scraping RemoteOK jobs, cleaning with Pandas, and loading into SQLite3",
    schedule_interval="@daily",  
    start_date=datetime(2026, 12, 1),
    catchup=False,
    tags=["dcap", "etl", "selenium", "sqlite"],
) as dag:

    scrape_task = PythonOperator(
        task_id="scrape_remoteok_jobs",
        python_callable=run_scraper,
    )

    clean_task = PythonOperator(
        task_id="clean_jobs_data",
        python_callable=run_cleaner,
    )

    load_task = PythonOperator(
        task_id="load_to_sqlite",
        python_callable=run_loader,
    )

    scrape_task >> clean_task >> load_task