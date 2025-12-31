from apscheduler.schedulers.blocking import BlockingScheduler
from scraper.amazon_scraper import scrape_amazon_jobs
from config.setting import SCRAPE_INTERVAL_MINUTES
from config.logging_config import logger
from datetime import datetime

def start_scheduler():
    scheduler = BlockingScheduler()
    scheduler.add_job(
        scrape_amazon_jobs,
        "interval",
        minutes=SCRAPE_INTERVAL_MINUTES,
        next_run_time=datetime.now(),   # 👈 immediate start
        max_instances=1,
        coalesce=True,
        misfire_grace_time=300
    )

    logger.info("Scheduler started")
    scheduler.start()

