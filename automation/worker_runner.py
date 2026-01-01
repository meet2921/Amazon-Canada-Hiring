import time
from scraper.amazon_scraper import scrape_amazon_jobs
from automation.hourly_matcher import hourly_match

SCRAPE_INTERVAL = 60 * 60      # 1 hour
MATCH_INTERVAL = 60 * 60      # 1 hour

last_scrape = 0
last_match = 0

print("[WORKER] Started background worker")

while True:
    now = time.time()

    if now - last_scrape >= SCRAPE_INTERVAL:
        print("[WORKER] Running Amazon scraper")
        scrape_amazon_jobs()
        last_scrape = now

    if now - last_match >= MATCH_INTERVAL:
        print("[WORKER] Running hourly matcher")
        hourly_match()
        last_match = now

    time.sleep(60)
