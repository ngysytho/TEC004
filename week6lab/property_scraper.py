import csv
import io
import json
import re
import sys
import time
from contextlib import redirect_stdout
from pathlib import Path
from urllib.parse import urljoin

try:
    import requests
    from bs4 import BeautifulSoup
except ImportError as exc:
    raise SystemExit(
        "Missing dependencies. Run './.venv/bin/python -m pip install requests beautifulsoup4'"
    ) from exc


PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from week2lab.housing_models import Property


SOURCE_URL = "https://alonhadat.com.vn/can-ban-nha-dat/ha-noi"
BASE_DIR = Path(__file__).resolve().parent
JSON_FILE = BASE_DIR / "scraped_data.json"
CSV_FILE = BASE_DIR / "scraped_data.csv"
PROGRESS_FILE = BASE_DIR / "scrape_progress.json"
SESSION_FILE = BASE_DIR / "alonhadat_session.json"
REQUEST_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/136.0.0.0 Safari/537.36"
    ),
    "Accept-Language": "vi,en-US;q=0.9,en;q=0.8",
    "Referer": "https://alonhadat.com.vn/",
}
REQUEST_DELAY_SECONDS = 2.5
VERIFY_RETRY_DELAYS = (3, 6, 10)


def is_verification_page(response):
    lowered_url = response.url.lower()
    lowered_text = response.text.lower()
    return "xac-thuc-nguoi-dung" in lowered_url or "vui lòng xác minh không phải robot" in lowered_text


def load_json_file(file_path, default_value):
    if not file_path.exists():
        return default_value

    with file_path.open(encoding="utf-8") as file_handle:
        return json.load(file_handle)


def save_json_file(file_path, payload):
    with file_path.open("w", encoding="utf-8") as file_handle:
        json.dump(payload, file_handle, indent=4, ensure_ascii=False)


def load_session_config():
    session_config = load_json_file(SESSION_FILE, {})
    if not isinstance(session_config, dict):
        raise ValueError(f"{SESSION_FILE.name} must contain a JSON object.")

    return session_config


def configure_session(session, session_config):
    session.headers.update(REQUEST_HEADERS)
    session.headers.update(session_config.get("headers", {}))

    cookies = session_config.get("cookies", {})
    if isinstance(cookies, dict):
        session.cookies.update(cookies)


def get_request_delay_seconds(session_config):
    configured_delay = session_config.get("delay_seconds", REQUEST_DELAY_SECONDS)
    try:
        return max(float(configured_delay), 0.0)
    except (TypeError, ValueError):
        return REQUEST_DELAY_SECONDS


def get_optional_int(session_config, key_name):
    raw_value = session_config.get(key_name)
    if raw_value in (None, ""):
        return None

    try:
        return int(raw_value)
    except (TypeError, ValueError):
        return None


def build_progress_payload(
    page_urls,
    completed_page_urls,
    raw_listings,
    discovery_complete,
):
    return {
        "page_urls": page_urls,
        "completed_page_urls": completed_page_urls,
        "raw_listings": raw_listings,
        "discovery_complete": discovery_complete,
    }


def load_progress():
    progress = load_json_file(
        PROGRESS_FILE,
        {
            "page_urls": [],
            "completed_page_urls": [],
            "raw_listings": [],
            "discovery_complete": False,
        },
    )
    if not isinstance(progress, dict):
        return {
            "page_urls": [],
            "completed_page_urls": [],
            "raw_listings": [],
            "discovery_complete": False,
        }

    return {
        "page_urls": progress.get("page_urls", []),
        "completed_page_urls": progress.get("completed_page_urls", []),
        "raw_listings": progress.get("raw_listings", []),
        "discovery_complete": progress.get("discovery_complete", False),
    }


def save_progress(page_urls, completed_page_urls, raw_listings, discovery_complete):
    payload = build_progress_payload(
        page_urls,
        completed_page_urls,
        raw_listings,
        discovery_complete,
    )
    save_json_file(PROGRESS_FILE, payload)


def show_verification_instructions(blocked_url):
    print("\n--- Verification page detected. Manual step required. ---")
    print(f"Blocked URL: {blocked_url}")
    print(
        f"1. Open the blocked URL in your browser and complete the captcha.\n"
        f"2. Copy the authenticated cookies into {SESSION_FILE.name}.\n"
        f"3. Run the scraper again. It will resume from {PROGRESS_FILE.name}."
    )


def fetch_page_html(session, url):
    retry_delays = (0, *VERIFY_RETRY_DELAYS)

    for delay_seconds in retry_delays:
        if delay_seconds:
            print(f"Verification page detected. Retrying in {delay_seconds}s: {url}")
            time.sleep(delay_seconds)

        response = session.get(url, timeout=20)

        if response.status_code != 200:
            print(f"--- Error: Request failed [{response.status_code}] for {url} ---")
            return None

        if not is_verification_page(response):
            return response.text

    show_verification_instructions(url)
    return None


def normalize_space(text):
    return " ".join(text.split())


def extract_page_number(page_url):
    matched = re.search(r"/trang-(\d+)", page_url)
    if matched:
        return int(matched.group(1))

    return 1


def build_page_url(page_number):
    if page_number <= 1:
        return SOURCE_URL

    return f"{SOURCE_URL}/trang-{page_number}"


def extract_pagination_links(html_text, current_url):
    soup = BeautifulSoup(html_text, "html.parser")
    page_links = {}
    next_group_url = None

    for anchor in soup.select("nav.page a[href]"):
        href = anchor.get("href", "").strip()
        if not href:
            continue

        absolute_url = urljoin(current_url, href)
        label = anchor.get_text(" ", strip=True)

        if label == ">>":
            next_group_url = absolute_url
            continue

        if label.isdigit():
            page_links[int(label)] = absolute_url

    page_links[extract_page_number(current_url)] = current_url
    return page_links, next_group_url


def discover_listing_page_urls(session, start_url, session_config):
    visited_nav_urls = set()
    queued_urls = [start_url]
    discovered_pages = {1: start_url}
    cached_html = {}
    discovery_complete = True

    print("STEP 1: Discover Listing Pages")
    while queued_urls:
        current_url = queued_urls.pop(0)
        if current_url in visited_nav_urls:
            continue

        html_text = fetch_page_html(session, current_url)
        if html_text is None:
            discovery_complete = False
            break

        visited_nav_urls.add(current_url)
        cached_html[current_url] = html_text
        page_links, next_group_url = extract_pagination_links(html_text, current_url)

        discovered_pages.update(page_links)
        print(
            f"Navigation page scanned: {current_url} | "
            f"Known pages: {len(discovered_pages)}"
        )

        if next_group_url and next_group_url not in visited_nav_urls:
            queued_urls.append(next_group_url)

        time.sleep(get_request_delay_seconds(session_config))

    ordered_page_urls = [page_url for _, page_url in sorted(discovered_pages.items())]
    print(f"Total listing pages discovered: {len(ordered_page_urls)}")
    return ordered_page_urls, cached_html, discovery_complete


def extract_raw_listings(html_text, current_url):
    soup = BeautifulSoup(html_text, "html.parser")
    raw_listings = []

    for listing_element in soup.select("article.property-item"):
        title_tag = listing_element.select_one("h3.property-title")
        address_tag = listing_element.select_one(".property-address")
        price_tag = listing_element.select_one(".price")
        area_tag = listing_element.select_one(".area")
        link_tag = listing_element.select_one("a.link[href]")
        price_value_tag = listing_element.select_one(".price [itemprop='price']")
        area_value_tag = listing_element.select_one(".area [itemprop='value']")

        if not title_tag or not address_tag or not price_tag or not area_tag:
            continue

        price_vnd = None
        if price_value_tag:
            raw_price_value = price_value_tag.get("value") or price_value_tag.get("content")
            if raw_price_value:
                try:
                    price_vnd = float(raw_price_value)
                except ValueError:
                    price_vnd = None

        sqm_value = None
        if area_value_tag:
            raw_area_value = area_value_tag.get_text(" ", strip=True)
            if raw_area_value:
                try:
                    sqm_value = float(raw_area_value.replace(",", "."))
                except ValueError:
                    sqm_value = None

        source_url = current_url
        if link_tag and link_tag.get("href"):
            source_url = urljoin(current_url, link_tag["href"])

        raw_listings.append(
            {
                "title": normalize_space(title_tag.get_text(" ", strip=True)),
                "address": normalize_space(address_tag.get_text(" ", strip=True)),
                "price": normalize_space(price_tag.get_text(" ", strip=True)),
                "sqm": normalize_space(area_tag.get_text(" ", strip=True)),
                "price_vnd": price_vnd,
                "sqm_value": sqm_value,
                "property_type_hint": "",
                "source_url": source_url,
            }
        )

    return raw_listings


def filter_page_urls(page_urls, session_config):
    start_page = get_optional_int(session_config, "start_page") or 1
    end_page = get_optional_int(session_config, "end_page")
    max_pages_per_run = get_optional_int(session_config, "max_pages_per_run")

    filtered_page_urls = [
        page_url
        for page_url in page_urls
        if extract_page_number(page_url) >= start_page
        and (end_page is None or extract_page_number(page_url) <= end_page)
    ]

    if max_pages_per_run is not None and max_pages_per_run > 0:
        filtered_page_urls = filtered_page_urls[:max_pages_per_run]

    return filtered_page_urls


def build_direct_page_urls(session_config):
    start_page = get_optional_int(session_config, "start_page") or 1
    end_page = get_optional_int(session_config, "end_page")
    max_pages_per_run = get_optional_int(session_config, "max_pages_per_run")

    if end_page is None or end_page < start_page:
        return []

    page_numbers = list(range(start_page, end_page + 1))
    if max_pages_per_run is not None and max_pages_per_run > 0:
        page_numbers = page_numbers[:max_pages_per_run]

    return [build_page_url(page_number) for page_number in page_numbers]


def should_use_direct_page_urls(session_config):
    return session_config.get("use_direct_page_urls", True)


def crawl_listing_pages(
    session,
    page_urls,
    cached_html,
    session_config,
    progress,
):
    raw_listings = list(progress["raw_listings"])
    completed_page_urls = list(progress["completed_page_urls"])
    completed_page_url_set = set(completed_page_urls)

    print("\nSTEP 2: Crawl Listing Pages")
    for page_number, page_url in enumerate(page_urls, start=1):
        if page_url in completed_page_url_set:
            print(f"Page [{page_number}] skipped (already saved): {page_url}")
            continue

        html_text = cached_html.get(page_url)
        if html_text is None:
            html_text = fetch_page_html(session, page_url)

        if html_text is None:
            save_progress(
                page_urls,
                completed_page_urls,
                raw_listings,
                progress["discovery_complete"],
            )
            return raw_listings, False

        page_raw_listings = extract_raw_listings(html_text, page_url)
        raw_listings.extend(page_raw_listings)
        completed_page_urls.append(page_url)
        completed_page_url_set.add(page_url)
        save_progress(
            page_urls,
            completed_page_urls,
            raw_listings,
            progress["discovery_complete"],
        )

        print(
            f"Page [{page_number}] scraped: {page_url} | "
            f"Listings found: {len(page_raw_listings)}"
        )
        time.sleep(get_request_delay_seconds(session_config))

    print(f"Total raw listings collected: {len(raw_listings)}")
    return raw_listings, True


def print_raw_preview(raw_listings, limit=3):
    print("\nSTEP 4: Raw Listing Preview")
    for index, listing in enumerate(raw_listings[:limit], start=1):
        print(f"Listing {index}:")
        print(f"Raw Title: {listing['title']}")
        print(f"Raw Address: {listing['address']}")
        print(f"Raw Price: {listing['price']}")
        print(f"Raw Area: {listing['sqm']}")
        print(f"Source URL: {listing['source_url']}")


def clean_price_text(raw_price):
    cleaned_text = raw_price.strip().lower()
    cleaned_text = cleaned_text.replace("giá:", "").replace(" ", "")

    if "thỏathuận" in cleaned_text or "liênhệ" in cleaned_text:
        raise ValueError("Price is not directly available.")

    if "tỷ" in cleaned_text:
        number_text = cleaned_text.split("tỷ")[0].replace(".", "").replace(",", ".")
        return float(number_text)

    if "triệu" in cleaned_text:
        number_text = cleaned_text.split("triệu")[0].replace(".", "").replace(",", ".")
        return float(number_text) / 1000

    raise ValueError("Unsupported price format.")


def clean_area_text(raw_area):
    cleaned_text = raw_area.strip().lower()
    cleaned_text = cleaned_text.replace("diện tích:", "").replace("m²", "").replace(" ", "")
    number_text = cleaned_text.split("-")[0].replace(",", ".")
    return int(float(number_text))


def infer_property_type(title_text):
    normalized_title = title_text.strip().lower()

    if any(keyword in normalized_title for keyword in ("biệt thự", "villa", "liền kề")):
        return "Villa"

    if any(keyword in normalized_title for keyword in ("chung cư", "căn hộ", "apartment")):
        return "Apartment"

    if any(keyword in normalized_title for keyword in ("shophouse", "shop house", "nhà phố")):
        return "Shophouse"

    if "đất" in normalized_title:
        return "Land"

    return "House"


def normalize_property_type(property_type_hint, title_text):
    normalized_hint = property_type_hint.strip().lower()

    if any(keyword in normalized_hint for keyword in ("biệt thự", "liền kề")):
        return "Villa"

    if any(keyword in normalized_hint for keyword in ("chung cư", "căn hộ")):
        return "Apartment"

    if "shophouse" in normalized_hint:
        return "Shophouse"

    if "đất" in normalized_hint:
        return "Land"

    if "nhà" in normalized_hint:
        return "House"

    return infer_property_type(title_text)


def build_clean_listing(raw_listing):
    if raw_listing["price_vnd"] is not None:
        clean_price = round(raw_listing["price_vnd"] / 1_000_000_000, 3)
    else:
        clean_price = clean_price_text(raw_listing["price"])

    if raw_listing["sqm_value"] is not None:
        clean_sqm = int(raw_listing["sqm_value"])
    else:
        clean_sqm = clean_area_text(raw_listing["sqm"])

    return {
        "title": raw_listing["title"],
        "address": raw_listing["address"],
        "price_bil_vnd": clean_price,
        "sqm": clean_sqm,
        "property_type": normalize_property_type(raw_listing["property_type_hint"], raw_listing["title"]),
        "source_url": raw_listing["source_url"],
    }


def listing_identity(listing):
    if listing.get("source_url"):
        return listing["source_url"]

    return f"{listing.get('title', '')}|{listing.get('address', '')}"


def deduplicate_listings(listings):
    deduplicated = []
    seen_identities = set()

    for listing in listings:
        identity = listing_identity(listing)
        if identity in seen_identities:
            continue

        seen_identities.add(identity)
        deduplicated.append(listing)

    return deduplicated


def clean_scraped_listings(raw_listings):
    cleaned_listings = []

    print("\nSTEP 5: Cleaning Preview")
    for index, raw_listing in enumerate(raw_listings, start=1):
        try:
            clean_listing = build_clean_listing(raw_listing)
            cleaned_listings.append(clean_listing)

            if index <= 3:
                print(f"Listing {index}:")
                print(
                    f"Raw -> Price: {raw_listing['price']} | Area: {raw_listing['sqm']}"
                )
                print(
                    f"Cleaned -> Price: {clean_listing['price_bil_vnd']} | "
                    f"SQM: {clean_listing['sqm']} | Type: {clean_listing['property_type']}"
                )
        except ValueError as error:
            if index <= 3:
                print(f"Listing {index}: skipped because {error}")

    unique_cleaned_listings = deduplicate_listings(cleaned_listings)
    print(
        f"Cleaned listings kept after dedupe: {len(unique_cleaned_listings)} "
        f"(from {len(cleaned_listings)})"
    )
    return unique_cleaned_listings


def load_existing_cleaned_listings(file_path):
    existing_payload = load_json_file(file_path, [])
    if not isinstance(existing_payload, list):
        return []

    existing_cleaned_listings = []
    for row in existing_payload:
        if not isinstance(row, dict):
            continue

        existing_cleaned_listings.append(
            {
                "title": row.get("title", ""),
                "address": row.get("address", ""),
                "price_bil_vnd": row.get("price_bil_vnd"),
                "sqm": row.get("sqm"),
                "property_type": row.get("property_type", ""),
                "source_url": row.get("source_url", ""),
            }
        )

    return deduplicate_listings(existing_cleaned_listings)


def merge_cleaned_listings(existing_cleaned_listings, new_cleaned_listings):
    merged_by_identity = {}

    for listing in existing_cleaned_listings:
        merged_by_identity[listing_identity(listing)] = listing

    for listing in new_cleaned_listings:
        merged_by_identity[listing_identity(listing)] = listing

    merged_cleaned_listings = list(merged_by_identity.values())
    return deduplicate_listings(merged_cleaned_listings)


def export_processed_results(raw_listings):
    print_raw_preview(raw_listings)

    cleaned_listings = clean_scraped_listings(raw_listings)
    existing_cleaned_listings = load_existing_cleaned_listings(JSON_FILE)
    merged_cleaned_listings = merge_cleaned_listings(
        existing_cleaned_listings,
        cleaned_listings,
    )

    print(
        f"Existing exported listings: {len(existing_cleaned_listings)} | "
        f"New cleaned listings: {len(cleaned_listings)} | "
        f"Merged total: {len(merged_cleaned_listings)}"
    )

    print("\nSTEP 6: Object Creation")
    scraped_results = create_property_objects(merged_cleaned_listings, start_id=5001)
    print(f"Total successfully created Property objects: {len(scraped_results)}")

    print("\nSTEP 7: Saving JSON and CSV")
    export_scraped_json(scraped_results, JSON_FILE)
    export_scraped_csv(scraped_results, CSV_FILE)
    show_file_preview(JSON_FILE, "scraped_data.json content:")
    show_file_preview(CSV_FILE, "scraped_data.csv content:")

    return scraped_results


def create_property_objects(cleaned_listings, start_id=5001):
    scraped_results = []

    for offset, listing in enumerate(cleaned_listings):
        prop_id = start_id + offset
        with redirect_stdout(io.StringIO()):
            property_object = Property(
                prop_id,
                listing["address"],
                listing["price_bil_vnd"],
                listing["sqm"],
            )

        if property_object.is_initialized():
            property_object.title = listing["title"]
            property_object.property_type = listing["property_type"]
            property_object.source_url = listing["source_url"]
            scraped_results.append(property_object)

    return scraped_results


def export_scraped_json(listings, filename):
    payload = [listing.__dict__ for listing in listings]
    save_json_file(Path(filename), payload)


def export_scraped_csv(listings, filename):
    with Path(filename).open("w", newline="", encoding="utf-8") as csv_file:
        writer = csv.writer(csv_file)
        writer.writerow(["id", "address", "price", "sqm", "property_type", "source_url"])

        for listing in listings:
            writer.writerow(
                [
                    listing.prop_id,
                    listing.address,
                    listing.price_bil_vnd,
                    listing.sqm,
                    getattr(listing, "property_type", ""),
                    getattr(listing, "source_url", ""),
                ]
            )


def show_file_preview(file_path, title, max_chars=2500):
    print(title)
    content = file_path.read_text(encoding="utf-8")
    if len(content) <= max_chars:
        print(content)
        return

    print(content[:max_chars])
    print("... [truncated]")


def main():
    session_config = load_session_config()
    progress = load_progress()

    try:
        with requests.Session() as session:
            configure_session(session, session_config)

            page_urls = []
            cached_html = {}

            if should_use_direct_page_urls(session_config):
                page_urls = build_direct_page_urls(session_config)
                progress["page_urls"] = page_urls
                progress["discovery_complete"] = True
                save_progress(
                    page_urls,
                    progress["completed_page_urls"],
                    progress["raw_listings"],
                    True,
                )
                print(
                    f"STEP 1: Direct page mode | Configured pages: {len(page_urls)}"
                )
            else:
                page_urls = progress["page_urls"]

            if not page_urls:
                print("No page URLs are configured for this run.")
                return

            if not should_use_direct_page_urls(session_config) and page_urls and progress["discovery_complete"]:
                print(
                    f"STEP 1: Resume mode | Known pages: {len(page_urls)} | "
                    f"Completed pages: {len(progress['completed_page_urls'])}"
                )
            elif not should_use_direct_page_urls(session_config):
                page_urls, cached_html, discovery_complete = discover_listing_page_urls(
                    session,
                    SOURCE_URL,
                    session_config,
                )
                if not page_urls:
                    return
                progress["page_urls"] = page_urls
                progress["discovery_complete"] = discovery_complete
                save_progress(
                    page_urls,
                    progress["completed_page_urls"],
                    progress["raw_listings"],
                    discovery_complete,
                )
                page_urls = filter_page_urls(page_urls, session_config)
                if not page_urls:
                    print("No page URLs matched the configured page range.")
                    return

            print(
                f"Pages selected for this run: {len(page_urls)} | "
                f"First page: {extract_page_number(page_urls[0])} | "
                f"Last page: {extract_page_number(page_urls[-1])}"
            )

            raw_listings, completed_all_pages = crawl_listing_pages(
                session,
                page_urls,
                cached_html,
                session_config,
                progress,
            )
            if not raw_listings:
                return

        export_processed_results(raw_listings)

        if completed_all_pages:
            print(f"Progress file updated: {PROGRESS_FILE.name}")
        else:
            print(
                f"Scraping paused before finishing all pages. "
                f"Update {SESSION_FILE.name} and rerun to continue."
            )
    except KeyboardInterrupt:
        print("\nKeyboardInterrupt received. Saving partial outputs from progress file.")
        latest_progress = load_progress()
        raw_listings = latest_progress.get("raw_listings", [])
        if raw_listings:
            export_processed_results(raw_listings)
            print(f"Partial progress preserved in {PROGRESS_FILE.name}.")
        else:
            print("No raw listings were available to export.")


if __name__ == "__main__":
    main()
