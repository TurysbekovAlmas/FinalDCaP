import json
import logging
import os
import platform
import time
from pathlib import Path
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.edge.options import Options as EdgeOptions
from selenium.webdriver.chrome.options import Options as ChromeOptions
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s - %(message)s"
)
logger = logging.getLogger("RemoteOKScraper")

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
RAW_OUTPUT_PATH = DATA_DIR / "raw_jobs.json"


def create_driver():
    """
    Creates a headless WebDriver instance.
    Uses Microsoft Edge on Windows and Chromium on Linux (Docker/Airflow).
    """
    system_name = platform.system().lower()
    user_agent = (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
    )

    if system_name == "windows":
        logger.info("Detected Windows environment. Initializing Headless Microsoft Edge...")
        options = EdgeOptions()
        options.add_argument("--headless=new")
        options.add_argument("--disable-gpu")
        options.add_argument("--window-size=1920,1080")
        options.add_argument("--no-sandbox")
        options.add_argument("--disable-dev-shm-usage")
        options.add_argument(f"user-agent={user_agent}")
        options.add_argument("--disable-blink-features=AutomationControlled")
        driver = webdriver.Edge(options=options)
    else:
        logger.info("Detected Linux/Docker environment. Initializing Headless Chromium...")
        options = ChromeOptions()
        options.binary_location = os.getenv("CHROME_BIN", "/usr/bin/chromium")
        options.add_argument("--headless=new")
        options.add_argument("--disable-gpu")
        options.add_argument("--window-size=1920,1080")
        options.add_argument("--no-sandbox")
        options.add_argument("--disable-dev-shm-usage")
        options.add_argument(f"user-agent={user_agent}")
        options.add_argument("--disable-blink-features=AutomationControlled")
        driver = webdriver.Chrome(options=options)

    return driver


def scrape_remoteok(target_count: int = 260, max_scrolls: int = 35) -> list[dict]:
    """
    Scrapes job postings from RemoteOK using Selenium with infinite scroll handling.
    Target count is set above 200 (default 260) to ensure >= 200 clean records after preprocessing.
    """
    url = "https://remoteok.com/"
    driver = create_driver()
    jobs_map = {}

    try:
        logger.info(f"Navigating to {url}")
        driver.get(url)

        WebDriverWait(driver, 20).until(
            EC.presence_of_element_located((By.CSS_SELECTOR, "table#jobsboard tr.job"))
        )
        time.sleep(2)

        last_height = driver.execute_script("return document.body.scrollHeight")
        stagnant_scrolls = 0

        for scroll_idx in range(1, max_scrolls + 1):
            job_rows = driver.find_elements(By.CSS_SELECTOR, "table#jobsboard tr.job")

            for row in job_rows:
                try:
                    job_id = row.get_attribute("data-id")
                    if not job_id or job_id in jobs_map:
                        continue

                    title_el = row.find_elements(By.CSS_SELECTOR, "td.company_and_position h2[itemprop='title']")
                    company_el = row.find_elements(By.CSS_SELECTOR, "td.company_and_position h3[itemprop='name']")
                    location_els = row.find_elements(By.CSS_SELECTOR, "td.company_and_position div.location")
                    tag_els = row.find_elements(By.CSS_SELECTOR, "td.tags div.tag h3")
                    time_el = row.find_elements(By.CSS_SELECTOR, "td.time time")
                    link_el = row.find_elements(By.CSS_SELECTOR, "td.company_and_position a.preventLink")

                    title = title_el[0].text.strip() if title_el else None
                    company = company_el[0].text.strip() if company_el else None

                    raw_locations = []
                    raw_salary = None
                    for loc in location_els:
                        txt = loc.text.strip()
                        if "$" in txt:
                            raw_salary = txt
                        elif txt:
                            raw_locations.append(txt)

                    tags = [t.text.strip() for t in tag_els if t.text.strip()]
                    posted_at = time_el[0].get_attribute("datetime") if time_el else None
                    job_url = link_el[0].get_attribute("href") if link_el else None

                    jobs_map[job_id] = {
                        "job_id": job_id,
                        "title": title,
                        "company": company,
                        "location_raw": ", ".join(raw_locations) if raw_locations else None,
                        "salary_raw": raw_salary,
                        "tags": tags,
                        "posted_at": posted_at,
                        "job_url": job_url,
                    }
                except Exception as row_err:
                    logger.debug(f"Skipping malformed row: {row_err}")
                    continue

            logger.info(f"Scroll {scroll_idx}/{max_scrolls} | Collected unique jobs: {len(jobs_map)}")

            if len(jobs_map) >= target_count:
                logger.info(f"Reached target count of {target_count} jobs.")
                break

            driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
            time.sleep(2.5)

            new_height = driver.execute_script("return document.body.scrollHeight")
            if new_height == last_height:
                stagnant_scrolls += 1
                logger.info(f"Page height unchanged ({stagnant_scrolls}/3)...")
                if stagnant_scrolls >= 3:
                    logger.info("No more dynamic content loading. Stopping scroll.")
                    break
            else:
                stagnant_scrolls = 0
                last_height = new_height

    finally:
        driver.quit()
        logger.info("WebDriver closed.")

    jobs_list = list(jobs_map.values())
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    with open(RAW_OUTPUT_PATH, "w", encoding="utf-8") as f:
        json.dump(jobs_list, f, ensure_ascii=False, indent=2)

    logger.info(f"Saved {len(jobs_list)} raw records to {RAW_OUTPUT_PATH}")
    return jobs_list


if __name__ == "__main__":
    scrape_remoteok(target_count=260)