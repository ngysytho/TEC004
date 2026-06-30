import argparse
import platform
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


def log_step(message):
    print(f"[STEP] {message}")


def demo_pause(seconds, reason=None):
    if seconds <= 0:
        return
    if reason:
        print(f"[PAUSE] {reason} ({seconds:.1f}s)")
    time.sleep(seconds)


def create_driver(headless=False, detach=False):
    options = ChromeOptions()
    options.add_argument("--disable-blink-features=AutomationControlled")
    options.add_argument("--disable-dev-shm-usage")
    options.add_argument("--no-sandbox")
    options.add_argument("--start-maximized")
    options.add_argument("--window-size=1600,1000")
    options.add_experimental_option("excludeSwitches", ["enable-automation"])
    options.add_experimental_option("useAutomationExtension", False)
    options.add_experimental_option("detach", detach)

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
    select_all_key = Keys.COMMAND if platform.system() == "Darwin" else Keys.CONTROL
    location_input.send_keys(select_all_key, "a")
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


def search_district(driver, wait, district_name, demo_delay=0):
    close_popup_if_present(driver)

    location_input = wait.until(
        EC.visibility_of_element_located((By.CSS_SELECTOR, SEARCH_INPUT_SELECTOR))
    )
    driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", location_input)
    log_step(f"Typing district: {district_name}")
    clear_and_type_search(location_input, district_name)
    demo_pause(demo_delay, "Watch the district search field")

    selected_option = select_matching_district(driver, district_name)
    demo_pause(demo_delay, "Watch the district dropdown selection")

    search_button = wait.until(
        EC.element_to_be_clickable((By.CSS_SELECTOR, SEARCH_BUTTON_SELECTOR))
    )
    log_step(f"Clicking search for: {selected_option}")
    driver.execute_script("arguments[0].click();", search_button)

    wait_for_listings(wait)
    print(f"Search results loaded for: {selected_option}")
    demo_pause(demo_delay, "Watch the search results load")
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


def run_single_district_demo(driver, wait, district_name, demo_delay=0):
    log_step("Opening the real estate website")
    driver.get(REAL_ESTATE_URL)
    demo_pause(demo_delay, "Watch Chrome open the website")

    search_district(driver, wait, district_name, demo_delay=demo_delay)
    save_screenshot(driver, "deliverable_9_1_tay_ho_results.png")

    log_step("Scrolling through the results")
    scroll_results(driver, pause_seconds=max(1.0, demo_delay or 1.5))
    save_screenshot(driver, "deliverable_9_3_scroll_results.png")


def run_multi_district_demo(driver, wait, districts, demo_delay=0):
    log_step("Reloading the website for the multi-district loop")
    driver.get(REAL_ESTATE_URL)
    demo_pause(demo_delay, "Watch the page reload before the loop")

    for district_name in districts:
        selected_option = search_district(driver, wait, district_name, demo_delay=demo_delay)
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
    parser.add_argument(
        "--demo-delay",
        type=float,
        default=1.5,
        help="Pause between visible browser steps so you can watch Chrome work.",
    )
    parser.add_argument(
        "--keep-open",
        action="store_true",
        help="Keep Chrome open after the script finishes until you press Enter.",
    )
    return parser.parse_args()


def main():
    args = parse_args()
    effective_demo_delay = 0 if args.headless else args.demo_delay
    driver = create_driver(headless=args.headless, detach=args.keep_open)
    wait = WebDriverWait(driver, args.wait_seconds)

    try:
        run_single_district_demo(
            driver,
            wait,
            args.single_district,
            demo_delay=effective_demo_delay,
        )
        run_multi_district_demo(
            driver,
            wait,
            DISTRICTS,
            demo_delay=effective_demo_delay,
        )
        if args.keep_open and not args.headless:
            input("Chrome is still open. Press Enter to close it...")
    finally:
        driver.quit()


if __name__ == "__main__":
    main()
