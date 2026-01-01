from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.common.exceptions import WebDriverException
from config.logging_config  import logger


def get_driver():
    """
    Create Chrome WebDriver using Selenium Manager (auto-matching Chrome 143+)
    """

    try:
        chrome_options = Options()
        chrome_options.add_argument("--headless=new")
        chrome_options.add_argument("--disable-gpu")
        chrome_options.add_argument("--no-sandbox")
        chrome_options.add_argument("--disable-dev-shm-usage")
        chrome_options.add_argument("--window-size=1920,1080")

        # ✅ Selenium Manager auto-resolves correct ChromeDriver
        driver = webdriver.Chrome(options=chrome_options)

        driver.set_page_load_timeout(30)
        driver.implicitly_wait(10)

        logger.info("Chrome WebDriver started successfully using Selenium Manager")
        return driver

    except WebDriverException as e:
        logger.error(f"Failed to start Chrome WebDriver: {e}")
        raise


def is_driver_alive(driver):
    try:
        _ = driver.current_url
        return True
    except Exception:
        return False
