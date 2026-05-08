import csv
import io
import json
import sys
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


def fetch_listing_page(url):
    response = requests.get(url, timeout=20, headers={"User-Agent": "Mozilla/5.0"})

    if response.status_code != 200:
        print(f"--- Error: Request failed with status code [{response.status_code}] ---")
        return None

    print("--- Connection Successful: Data Received ---")
    return response.text


def find_next_page_url(html_text, current_url):
    soup = BeautifulSoup(html_text, "html.parser")
    next_link = soup.find("link", rel="next")

    if not next_link or not next_link.get("href"):
        return None

    return urljoin(current_url, next_link["href"])


def extract_raw_listings(html_text):
    soup = BeautifulSoup(html_text, "html.parser")
    listing_elements = soup.find_all("article", class_="property-item")
    raw_listings = []

    for listing_element in listing_elements:
        title_tag = listing_element.find("h3", class_="property-title")
        address_tag = listing_element.find("div", class_="property-address")
        price_tag = listing_element.find("span", class_="price")
        area_tag = listing_element.find("span", class_="area")

        if not title_tag or not address_tag or not price_tag or not area_tag:
            continue

        raw_listings.append(
            {
                "title": title_tag.get_text(" ", strip=True),
                "address": address_tag.get_text(" ", strip=True),
                "price": price_tag.get_text(" ", strip=True),
                "sqm": area_tag.get_text(" ", strip=True),
            }
        )

    return raw_listings


def crawl_all_pages(start_url):
    visited_urls = set()
    all_raw_listings = []
    current_url = start_url
    page_number = 1

    while current_url and current_url not in visited_urls:
        html_text = fetch_listing_page(current_url)
        if html_text is None:
            break

        page_raw_listings = extract_raw_listings(html_text)
        all_raw_listings.extend(page_raw_listings)
        visited_urls.add(current_url)

        print(
            f"Page [{page_number}] scraped: {current_url} | "
            f"Listings found: {len(page_raw_listings)}"
        )

        current_url = find_next_page_url(html_text, current_url)
        page_number += 1

    print(
        f"Total pages scraped: {len(visited_urls)} | "
        f"Total raw listings collected: {len(all_raw_listings)}"
    )
    return all_raw_listings


def print_raw_preview(raw_listings, limit=3):
    print("\nSTEP 2: Raw Listing Preview")
    for index, listing in enumerate(raw_listings[:limit], start=1):
        print(f"Listing {index}:")
        print(f"Raw Title: {listing['title']}")
        print(f"Raw Address: {listing['address']}")
        print(f"Raw Price: {listing['price']}")
        print(f"Raw Area: {listing['sqm']}")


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


def build_clean_listing(raw_listing):
    clean_price = clean_price_text(raw_listing["price"])
    clean_sqm = clean_area_text(raw_listing["sqm"])
    return {
        "title": raw_listing["title"],
        "address": raw_listing["address"],
        "price_bil_vnd": clean_price,
        "sqm": clean_sqm,
        "property_type": infer_property_type(raw_listing["title"]),
    }


def clean_scraped_listings(raw_listings):
    cleaned_listings = []

    print("\nSTEP 3: Cleaning Preview")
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

    return cleaned_listings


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
            scraped_results.append(property_object)

    return scraped_results


def export_scraped_json(listings, filename):
    payload = [listing.__dict__ for listing in listings]
    with Path(filename).open("w", encoding="utf-8") as json_file:
        json.dump(payload, json_file, indent=4, ensure_ascii=False)


def export_scraped_csv(listings, filename):
    with Path(filename).open("w", newline="", encoding="utf-8") as csv_file:
        writer = csv.writer(csv_file)
        writer.writerow(["id", "address", "price", "sqm"])

        for listing in listings:
            writer.writerow(
                [
                    listing.prop_id,
                    listing.address,
                    listing.price_bil_vnd,
                    listing.sqm,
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
    raw_listings = crawl_all_pages(SOURCE_URL)
    if not raw_listings:
        return

    print_raw_preview(raw_listings)

    cleaned_listings = clean_scraped_listings(raw_listings)

    print("\nSTEP 4: Object Creation")
    scraped_results = create_property_objects(cleaned_listings, start_id=5001)
    print(f"Total successfully created Property objects: {len(scraped_results)}")

    print("\nSTEP 5: Saving JSON and CSV")
    export_scraped_json(scraped_results, JSON_FILE)
    export_scraped_csv(scraped_results, CSV_FILE)
    show_file_preview(JSON_FILE, "scraped_data.json content:")
    show_file_preview(CSV_FILE, "scraped_data.csv content:")


if __name__ == "__main__":
    main()
