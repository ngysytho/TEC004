import argparse
import time
import unicodedata
from pathlib import Path

from selenium import webdriver
from selenium.common.exceptions import (
    NoSuchElementException,
    TimeoutException,
)
from selenium.webdriver import ChromeOptions
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.select import Select
from selenium.webdriver.support.ui import WebDriverWait


BASE_DIR = Path(__file__).resolve().parent
SCREENSHOT_DIR = BASE_DIR / "screenshots"
REAL_ESTATE_URL = "https://alonhadat.com.vn/can-ban-nha-dat/ha-noi"
LISTING_SELECTOR = "article.property-item"
SEARCH_INPUT_SELECTOR = "#location"
DISTRICT_SELECT_SELECTOR = "#ctl00_content_slDistrict"
SEARCH_BUTTON_SELECTOR = ".property-search-box .btnsearch"
POPUP_CLOSE_SELECTORS = (
    ".modal .close",
    ".modal button.close",
    ".popup .close",
    ".popup-close",
    ".btn-close",
    "[aria-label='Close']",
    "[title='Close']",
    ".fancybox-close-small",
)
DISTRICTS = ["Tay Ho", "Cau Giay", "Dong Da"]


def normalize_text(text):
    text = text.replace("Đ", "D").replace("đ", "d")
    normalized = unicodedata.normalize("NFD", text)
    stripped = "".join(char for char in normalized if unicodedata.category(char) != "Mn")
    return " ".join(stripped.lower().split())


def create_driver(headless=False):
    options = ChromeOptions()
    options.add_argument("--disable-blink-features=AutomationControlled")
    options.add_argument("--disable-dev-shm-usage")
    options.add_argument("--no-sandbox")
    options.add_argument("--start-maximized")
    options.add_argument("--window-size=1600,1000")
    options.add_experimental_option("excludeSwitches", ["enable-automation"])
    options.add_experimental_option("useAutomationExtension", False)

    if headless:
        options.add_argument("--headless=new")

    driver = webdriver.Chrome(service=Service(), options=options)
    driver.execute_script(
        "Object.defineProperty(navigator, 'webdriver', {get: () => undefined})"
    )
    return driver


def save_screenshot(driver, filename):
    SCREENSHOT_DIR.mkdir(parents=True, exist_ok=True)
    output_path = SCREENSHOT_DIR / filename
    driver.save_screenshot(str(output_path))
    print(f"Saved screenshot: {output_path}")


def close_popup_if_present(driver):
    for selector in POPUP_CLOSE_SELECTORS:
        try:
            close_button = driver.find_element(By.CSS_SELECTOR, selector)
            if close_button.is_displayed():
                driver.execute_script("arguments[0].click();", close_button)
                print(f"Closed popup with selector: {selector}")
                return
        except NoSuchElementException:
            pass


def wait_for_listings(wait):
    return wait.until(EC.presence_of_element_located((By.CSS_SELECTOR, LISTING_SELECTOR)))


def clear_and_type_search(location_input, district_name):
    location_input.click()
    location_input.send_keys(Keys.COMMAND, "a")
    location_input.send_keys(Keys.DELETE)
    location_input.send_keys(district_name)


def select_matching_district(driver, district_name):
    district_select = Select(driver.find_element(By.CSS_SELECTOR, DISTRICT_SELECT_SELECTOR))
    normalized_target = normalize_text(district_name)

    for option in district_select.options:
        option_text = option.text.strip()
        if not option_text:
            continue

        normalized_option = normalize_text(option_text)
        if normalized_target in normalized_option:
            district_select.select_by_visible_text(option_text)
            print(f"Selected district option: {option_text}")
            return option_text

    raise ValueError(f"Could not find district option matching: {district_name}")


def search_district(driver, wait, district_name):
    close_popup_if_present(driver)

    location_input = wait.until(
        EC.visibility_of_element_located((By.CSS_SELECTOR, SEARCH_INPUT_SELECTOR))
    )
    driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", location_input)
    clear_and_type_search(location_input, district_name)

    selected_option = select_matching_district(driver, district_name)

    search_button = wait.until(
        EC.element_to_be_clickable((By.CSS_SELECTOR, SEARCH_BUTTON_SELECTOR))
    )
    driver.execute_script("arguments[0].click();", search_button)

    wait_for_listings(wait)
    print(f"Search results loaded for: {selected_option}")
    return selected_option


def count_listings(driver):
    return len(driver.find_elements(By.CSS_SELECTOR, LISTING_SELECTOR))


def scroll_results(driver, scroll_rounds=5, pause_seconds=1.5):
    counts = []
    for round_number in range(1, scroll_rounds + 1):
        driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
        time.sleep(pause_seconds)
        listing_count = count_listings(driver)
        counts.append(listing_count)
        print(f"Scroll {round_number}: {listing_count} listings visible")
    return counts


def run_single_district_demo(driver, wait, district_name):
    driver.get(REAL_ESTATE_URL)
    search_district(driver, wait, district_name)
    save_screenshot(driver, "deliverable_9_1_tay_ho_results.png")

    scroll_results(driver)
    save_screenshot(driver, "deliverable_9_3_scroll_results.png")


def run_multi_district_demo(driver, wait, districts):
    driver.get(REAL_ESTATE_URL)

    for district_name in districts:
        selected_option = search_district(driver, wait, district_name)
        listing_count = count_listings(driver)
        print(f"{selected_option}: {listing_count} listings found")

    save_screenshot(driver, "deliverable_9_4_multi_district_loop.png")


def parse_args():
    parser = argparse.ArgumentParser(
        description="Week 9 Selenium lab for dynamic real estate scraping."
    )
    parser.add_argument(
        "--headless",
        action="store_true",
        help="Run Chrome in headless mode.",
    )
    parser.add_argument(
        "--single-district",
        default="Tay Ho",
        help="District name for the Step 1 single-search demo.",
    )
    parser.add_argument(
        "--wait-seconds",
        type=int,
        default=20,
        help="Explicit wait timeout in seconds.",
    )
    return parser.parse_args()


def main():
    args = parse_args()
    driver = create_driver(headless=args.headless)
    wait = WebDriverWait(driver, args.wait_seconds)

    try:
        run_single_district_demo(driver, wait, args.single_district)
        run_multi_district_demo(driver, wait, DISTRICTS)
    finally:
        driver.quit()


if __name__ == "__main__":
    main()
