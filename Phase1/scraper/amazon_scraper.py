#!/usr/bin/env python3
"""
Amazon Canada Job Scraper – FINAL VERSION (Delta Based, PostgreSQL)

✔ New jobs only
✔ Update only if JD / Location / Qualifications change
✔ Scheduler Safe
✔ Duplicate Safe
"""

import time
import logging
import hashlib
from pathlib import Path
from datetime import datetime
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from bs4 import BeautifulSoup
import psycopg2

# =====================================================
# CONFIG
# =====================================================

DB_CONFIG = {
    "dbname": "amazon_hiring_db",
    "user": "postgres",
    "password": "2004",
    "host": "localhost",
    "port": 5432
}

AMAZON_JOBS_URL = (
    "https://www.amazon.jobs/en/search"
    "?loc_query=Canada&country=CAN"
)

PAGE_LOAD_WAIT = 5
MAX_PAGES = 30

# =====================================================
# LOGGING
# =====================================================

ROOT_DIR = Path(__file__).resolve().parents[2]
LOG_DIR = ROOT_DIR / "data" / "logs"
LOG_DIR.mkdir(parents=True, exist_ok=True)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
    handlers=[
        logging.FileHandler(LOG_DIR / "scraper.log", encoding="utf-8"),
        logging.StreamHandler()
    ]
)

logger = logging.getLogger(__name__)

# =====================================================
# DATABASE
# =====================================================

def get_connection():
    return psycopg2.connect(**DB_CONFIG)

# =====================================================
# UTILITIES
# =====================================================

def generate_hash(*fields):
    combined = "|".join(f or "" for f in fields)
    return hashlib.sha256(combined.encode("utf-8")).hexdigest()


def safe_text(el):
    return el.get_text(" ", strip=True) if el else None


def extract_posted_date(card):
    span = card.select_one("span.posting-date")
    if not span:
        return None

    text = span.get_text(strip=True).replace("Posted", "").strip()
    try:
        return datetime.strptime(text, "%B %d, %Y").date()
    except Exception:
        return None


def extract_section(soup, title):
    header = soup.find(
        ["h2", "h3"],
        string=lambda x: x and title.lower() in x.lower()
    )
    if not header:
        return None

    content = []
    sib = header.find_next_sibling()
    while sib and sib.name not in ["h2", "h3"]:
        content.append(sib.get_text(" ", strip=True))
        sib = sib.find_next_sibling()

    return "\n".join(content) if content else None


def extract_description(soup):
    header = soup.find(
        "h2",
        string=lambda x: x and "description" in x.lower()
    )
    if not header:
        return None

    content = []
    sib = header.find_next_sibling()
    while sib and sib.name != "h2":
        content.append(sib.get_text(" ", strip=True))
        sib = sib.find_next_sibling()

    return "\n".join(content) if content else None

# =====================================================
# SELENIUM
# =====================================================

def create_driver():
    options = Options()
    options.add_argument("--headless=new")
    options.add_argument("--window-size=1920,1080")
    options.add_argument("--disable-gpu")
    options.add_argument("--no-sandbox")
    return webdriver.Chrome(options=options)

# =====================================================
# JOB DETAIL
# =====================================================

def scrape_job_detail(driver, url):
    driver.get(url)
    time.sleep(PAGE_LOAD_WAIT)

    soup = BeautifulSoup(driver.page_source, "html.parser")
    description = extract_description(soup)
    basic = extract_section(soup, "Basic Qualifications")
    preferred = extract_section(soup, "Preferred Qualifications")

    return description, basic, preferred

# =====================================================
# MAIN SCRAPER
# =====================================================

def scrape_amazon_jobs():
    logger.info("Starting Amazon Canada delta scrape (PostgreSQL)")
    driver = create_driver()
    conn = get_connection()
    cur = conn.cursor()

    try:
        offset = 0
        page = 1

        while page <= MAX_PAGES:
            logger.info(f"Scraping page {page}")
            driver.get(f"{AMAZON_JOBS_URL}&offset={offset}")
            time.sleep(PAGE_LOAD_WAIT)

            soup = BeautifulSoup(driver.page_source, "html.parser")
            cards = soup.select("div.job-tile")

            if not cards:
                break

            for card in cards:
                link = card.select_one("a[href*='/jobs/']")
                if not link:
                    continue

                job_url = "https://www.amazon.jobs" + link["href"]
                job_id = link["href"].split("/jobs/")[1].split("/")[0]

                title = safe_text(card.select_one("h3"))
                posted_date = extract_posted_date(card)

                loc_div = card.select_one("div.location-and-id")
                location = (
                    loc_div.get_text(" ", strip=True).split("|")[0].strip()
                    if loc_div else None
                )

                cur.execute(
                    "SELECT content_hash FROM amazon_jobs WHERE job_id=%s",
                    (job_id,)
                )
                row = cur.fetchone()

                description, basic, preferred = scrape_job_detail(driver, job_url)

                new_hash = generate_hash(
                    description,
                    basic,
                    preferred,
                    location
                )

                if row and row[0] == new_hash:
                    continue

                cur.execute("""
                    INSERT INTO amazon_jobs (
                        job_id, title, location, job_url,
                        description, basic_qualifications,
                        preferred_qualifications, posted_date,
                        content_hash, scraped_at, processed
                    )
                    VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,NOW(),FALSE)
                    ON CONFLICT (job_id) DO UPDATE SET
                        title = EXCLUDED.title,
                        location = EXCLUDED.location,
                        description = EXCLUDED.description,
                        basic_qualifications = EXCLUDED.basic_qualifications,
                        preferred_qualifications = EXCLUDED.preferred_qualifications,
                        posted_date = EXCLUDED.posted_date,
                        content_hash = EXCLUDED.content_hash,
                        scraped_at = NOW(),
                        processed = FALSE
                """, (
                    job_id,
                    title,
                    location,
                    job_url,
                    description,
                    basic,
                    preferred,
                    posted_date,
                    new_hash
                ))

                conn.commit()

            offset += 10
            page += 1

    finally:
        driver.quit()
        cur.close()
        conn.close()
        logger.info("Scraping finished")

# =====================================================
# ENTRY POINT
# =====================================================

if __name__ == "__main__":
    scrape_amazon_jobs()
