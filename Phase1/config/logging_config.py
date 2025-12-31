import logging
import os

LOG_PATH = "logs/scraper.log"
os.makedirs("logs", exist_ok=True)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
    handlers=[
        logging.FileHandler(LOG_PATH),
        logging.StreamHandler()
    ]
)

logger = logging.getLogger("AmazonScraper")
logger.info("Logging is configured. Logs will be saved to %s", LOG_PATH)