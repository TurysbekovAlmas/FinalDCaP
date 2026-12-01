import json
import logging
import os
import re
from datetime import datetime, timezone
from pathlib import Path

from selenium import webdriver
from selenium.common.exceptions import (
    NoSuchElementException,
    StaleElementReferenceException,
    TimeoutException,
    WebDriverException,
)
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait

logger = logging.getLogger(__name__)

BASE_URL = "https://webscraper.io/test-sites/e-commerce/scroll"
ROOT_SECTIONS = ["computers", "phones"]
SEED_CATEGORIES = ["computers/laptops", "computers/tablets", "phones/touch"]

CARD_SELECTOR = "div.thumbnail"
TITLE_SELECTOR = "a.title"
PRICE_SELECTOR = ".price"
DESCRIPTION_SELECTOR = ".description"
REVIEWS_SELECTOR = ".review-count"
RATING_SELECTOR = "[data-rating]"

CATEGORY_LINK = re.compile(
    r"/e-commerce/scroll/(computers|phones)/([a-z0-9\-]+)/?$"
)
PRODUCT_ID = re.compile(r"/product/(\d+)")


def build_driver():
    options = Options()
    options.add_argument("--headless=new")
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    options.add_argument("--disable-gpu")
    options.add_argument("--window-size=1920,1080")
    options.add_argument("--lang=en-US")

    binary = os.environ.get("CHROME_BINARY")
    if binary:
        options.binary_location = binary

    driver_path = os.environ.get("CHROMEDRIVER_PATH")
    service = Service(driver_path) if driver_path else Service()
    driver = webdriver.Chrome(service=service, options=options)
    driver.set_page_load_timeout(60)
    return driver


def count_cards(driver):
    return len(driver.find_elements(By.CSS_SELECTOR, CARD_SELECTOR))


def discover_categories(driver):
    found = set(SEED_CATEGORIES)
    for section in ROOT_SECTIONS:
        driver.get(f"{BASE_URL}/{section}")
        for link in driver.find_elements(By.TAG_NAME, "a"):
            try:
                href = link.get_attribute("href") or ""
            except StaleElementReferenceException:
                continue
            match = CATEGORY_LINK.search(href)
            if match:
                found.add(f"{match.group(1)}/{match.group(2)}")
    categories = sorted(found)
    logger.info("Categories to scrape: %s", categories)
    return categories


def scroll_to_end(driver, wait_seconds=4, max_idle_rounds=2, max_rounds=150):
    known = count_cards(driver)
    idle_rounds = 0
    for round_no in range(1, max_rounds + 1):
        height = driver.execute_script("return document.body.scrollHeight")
        driver.execute_script("window.scrollTo(0, Math.max(0, arguments[0] - 900));", height)
        driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
        try:
            WebDriverWait(driver, wait_seconds).until(lambda d: count_cards(d) > known)
            idle_rounds = 0
        except TimeoutException:
            idle_rounds += 1
        current = count_cards(driver)
        logger.info("Scroll round %d: %d cards loaded", round_no, current)
        known = current
        if idle_rounds >= max_idle_rounds:
            break
    return known


def read_text(card, selector):
    try:
        return card.find_element(By.CSS_SELECTOR, selector).text
    except NoSuchElementException:
        return None


def parse_card(card, category, subcategory, scraped_at):
    try:
        link = card.find_element(By.CSS_SELECTOR, TITLE_SELECTOR)
    except NoSuchElementException:
        return None

    href = link.get_attribute("href")
    id_match = PRODUCT_ID.search(href or "")

    rating = None
    rating_elements = card.find_elements(By.CSS_SELECTOR, RATING_SELECTOR)
    if rating_elements:
        rating = rating_elements[0].get_attribute("data-rating")
    if rating is None:
        rating = len(card.find_elements(By.CSS_SELECTOR, ".ws-icon-star"))

    return {
        "product_id": id_match.group(1) if id_match else None,
        "name": link.get_attribute("title") or link.text,
        "category": category,
        "subcategory": subcategory,
        "price": read_text(card, PRICE_SELECTOR),
        "description": read_text(card, DESCRIPTION_SELECTOR),
        "reviews_count": read_text(card, REVIEWS_SELECTOR),
        "rating": rating,
        "url": href,
        "scraped_at": scraped_at,
    }


def scrape_category(driver, path, scraped_at):
    category, subcategory = path.split("/")
    url = f"{BASE_URL}/{path}"
    logger.info("Opening %s", url)
    driver.get(url)
    WebDriverWait(driver, 20).until(lambda d: count_cards(d) > 0)
    total = scroll_to_end(driver)

    records = []
    for card in driver.find_elements(By.CSS_SELECTOR, CARD_SELECTOR):
        try:
            record = parse_card(card, category, subcategory, scraped_at)
        except StaleElementReferenceException:
            continue
        if record:
            records.append(record)
    logger.info("Category %s: %d cards on page, %d parsed", path, total, len(records))
    return records


def scrape(output_path):
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    scraped_at = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")

    driver = build_driver()
    records = []
    try:
        for path in discover_categories(driver):
            try:
                records.extend(scrape_category(driver, path, scraped_at))
            except (TimeoutException, WebDriverException) as error:
                logger.error("Category %s failed: %s", path, error)
    finally:
        driver.quit()

    if not records:
        raise RuntimeError("Scraper collected no records")

    with output_path.open("w", encoding="utf-8") as handle:
        json.dump(records, handle, ensure_ascii=False, indent=2)
    logger.info("Saved %d raw records to %s", len(records), output_path)
    return len(records)


if __name__ == "__main__":
    from src import config

    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    scrape(config.RAW_PATH)
