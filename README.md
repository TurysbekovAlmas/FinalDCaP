# E-commerce Scroll Pipeline

A small data pipeline that takes product data from a JavaScript-rendered website and stores it in SQLite. The pipeline is scheduled with Apache Airflow.

Course: Data Collection and Preparation (final project).

## Website

Source: https://webscraper.io/test-sites/e-commerce/scroll

A mock online store with computers and phones. Product lists are loaded dynamically: the page shows only a part of the items and loads the rest while the user scrolls down. A plain HTTP request returns only the first cards, so a real browser is required. The scraper uses Selenium with headless Chrome, scrolls every category until the number of cards stops growing, and then reads the cards.

Scraped categories: `computers/laptops`, `computers/tablets`, `phones/touch`. Additional subcategories found on the section pages are added automatically.

Fields collected per product: product id, name, category, subcategory, price, description, number of reviews, rating, URL, scrape time.

## Project structure

```
.
├── airflow_dag.py        Airflow DAG: scrape -> clean -> load
├── run_pipeline.py       Runs the same three steps without Airflow
├── show_data.py          Prints summary queries from the SQLite database
├── Dockerfile            Airflow image with Chromium and Selenium
├── docker-compose.yml    Starts Airflow on http://localhost:8080
├── requirements.txt      Python dependencies for running without Docker
├── sql/schema.sql        Table creation script
├── src/
│   ├── config.py         Paths and settings
│   ├── scraper.py        Selenium scraper
│   ├── cleaner.py        Cleaning with pandas
│   └── loader.py         Loading into SQLite
├── data/                 raw.json, clean.csv, output.db are created here
└── logs/                 Airflow task logs
```

## Database schema

Defined in `sql/schema.sql` and applied automatically by the loader.

`products`

| column | type | description |
|---|---|---|
| id | INTEGER PK | surrogate key |
| run_id | TEXT | identifier of the pipeline run |
| product_id | INTEGER | product id taken from the site |
| name | TEXT | normalized product name |
| brand | TEXT | first word of the name |
| category | TEXT | computers or phones |
| subcategory | TEXT | laptops, tablets, touch |
| price | REAL | price in USD |
| description | TEXT | product description |
| reviews_count | INTEGER | number of reviews |
| rating | INTEGER | rating from 0 to 5 |
| url | TEXT | product page |
| scraped_at | TEXT | UTC time of scraping |

`UNIQUE (run_id, product_id)` makes loading idempotent: repeating a run does not create duplicates. Every run adds a new snapshot of the catalog, so price changes can be tracked over time.

`pipeline_runs` stores `run_id`, `finished_at` and `rows_loaded` for each run.

## Cleaning steps

1. Whitespace in text fields is collapsed and trimmed, empty strings become missing values.
2. Category names are lowercased.
3. Price is converted from text like `$899.99` to a float.
4. Review count is extracted from text like `10 reviews` and converted to an integer.
5. Rating is converted to an integer between 0 and 5.
6. Rows without product id, name, price, category or URL are dropped.
7. Missing description becomes an empty string, missing reviews and rating become 0.
8. Brand is derived from the product name.
9. Duplicates are removed by product id.

The cleaner logs a warning if fewer than 200 records remain.

## Run the scraper without Airflow

Requirements: Python 3.10+ and Google Chrome.

```
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python run_pipeline.py
python show_data.py
```

Single steps can also be run separately:

```
python -m src.scraper
python -m src.cleaner
python -m src.loader
```

## Run Airflow

Requirements: Docker Desktop (or Docker Engine with the compose plugin).

```
docker compose build
docker compose up
```

On Linux, run `echo AIRFLOW_UID=$(id -u) > .env` once before the first start.

When the log shows that the webserver is running, open http://localhost:8080 and sign in with `admin` / `admin`.

1. Find the DAG `webscraper_products_pipeline`. It is enabled by default.
2. Press the trigger button to start a run immediately.
3. Open the run in the Grid view and select a task, then open the Logs tab.

Schedule: `@daily`, that is once every 24 hours. `catchup` is disabled and only one run can be active at a time. Each task is retried twice with a two minute delay.

Task logs are also written to the `logs/` directory on the host machine.

Stop the containers with `docker compose stop`. Remove them with `docker compose down`.

## Expected output

The DAG graph shows three green tasks: `scrape`, `clean`, `load`.

The log of the `scrape` task shows scroll rounds with a growing number of cards for every category and the number of saved raw records.

The log of the `clean` task shows how many rows were dropped and how many duplicates were removed.

The log of the `load` task ends with lines similar to:

```
Step 3/3: loading started, run_id=manual__2026-12-01T10:00:00+00:00
Run manual__2026-12-01T10:00:00+00:00: inserted N rows, N rows stored for this run
Table products now holds N rows in total (/opt/airflow/project/data/output.db)
Pipeline completed successfully
```

Result files in `data/`: `raw.json`, `clean.csv`, `output.db`.

Check the database:

```
python show_data.py
```

or

```
sqlite3 data/output.db "SELECT COUNT(*) FROM products;"
```
