# RemoteOK Dynamic Job Board ETL Pipeline

An automated end-to-end data engineering pipeline that scrapes dynamic job postings from **RemoteOK** using Selenium, cleans and normalizes the extracted records with Pandas, loads the structured dataset into a **SQLite3** database, and orchestrates daily execution via **Apache Airflow**.

## 1. Website Description
- **Target Website:** [RemoteOK](https://remoteok.com/)
- **Dynamic Behavior:** The job board uses JavaScript-driven infinite scrolling (`table#jobsboard tr.job`) to dynamically load additional job postings into the DOM as the user scrolls down the page.
- **Extracted Fields:** `job_id`, `title`, `company`, `location`, `salary_min`, `salary_max`, `tags`, `posted_at`, `job_url`.

## 2. Project Structure
```text
remoteok-etl-pipeline/
├── README.md
├── requirements.txt
├── schema.sql
├── Dockerfile
├── docker-compose.yaml
├── airflow_dag.py
├── src/
│   ├── __init__.py
│   ├── scraper.py
│   ├── cleaner.py
│   └── loader.py
└── data/
    ├── raw_jobs.json
    ├── clean_jobs.csv
    └── output.db