# from selenium import webdriver
# from selenium.webdriver.chrome.options import Options
# from selenium.webdriver.chrome.service import Service
# import shutil
# import subprocess
# import os


# def get_chrome_version():
#     try:
#         output = subprocess.check_output(
#             r'reg query "HKEY_CURRENT_USER\Software\Google\Chrome\BLBeacon" /v version',
#             shell=True
#         )
#         return output.decode().strip().split()[-1]
#     except Exception:
#         return None


# def get_driver():
#     options = Options()
#     options.add_argument("--headless=new")
#     options.add_argument("--disable-blink-features=AutomationControlled")
#     options.add_argument("--window-size=1920,1080")

#     chrome_version = get_chrome_version()
#     if not chrome_version:
#         raise RuntimeError("Chrome not found")

#     major_version = chrome_version.split(".")[0]

#     driver_path = shutil.which("chromedriver")

#     if not driver_path:
#         raise RuntimeError(
#             "chromedriver not found in PATH. "
#             "Please install matching ChromeDriver."
#         )

#     service = Service(driver_path)
#     return webdriver.Chrome(service=service, options=options)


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
