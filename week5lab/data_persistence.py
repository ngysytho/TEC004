import csv
import json
from pathlib import Path
from unittest.mock import patch


BASE_DIR = Path(__file__).resolve().parent
JSON_FILE = BASE_DIR / "listings.json"
CSV_FILE = BASE_DIR / "market_report.csv"
LOG_FILE = BASE_DIR / "system.log"


class Property:
    def __init__(self, prop_id, address, price_bil_vnd, sqm):
        self.prop_id = prop_id
        self.address = address
        self.price_bil_vnd = price_bil_vnd
        self.sqm = sqm


class Apartment(Property):
    def __init__(self, prop_id, address, price, sqm, floor_level):
        super().__init__(prop_id, address, price, sqm)
        self.floor_level = floor_level

    def display_listing(self):
        actual_area = self.sqm * 1.05
        print(
            f"[APT] ID: [{self.prop_id}] | Floor [{self.floor_level}] | "
            f"[{self.address}] | [{self.price_bil_vnd}]B VND | "
            f"Area: [{actual_area:.2f}] sqm."
        )


class Villa(Property):
    def __init__(self, prop_id, address, price, sqm, has_pool):
        super().__init__(prop_id, address, price, sqm)
        self.has_pool = has_pool

    def display_listing(self):
        pool_status = "Yes" if self.has_pool else "No"
        print(
            f"[VILLA] ID: [{self.prop_id}] | [{self.address}] | "
            f"[{self.price_bil_vnd}]B VND | Pool: [{pool_status}]"
        )


class Penthouse(Property):
    def __init__(self, prop_id, address, price, sqm, has_private_elevator):
        super().__init__(prop_id, address, price, sqm)
        self.has_private_elevator = has_private_elevator

    def display_listing(self):
        elevator_status = "Yes" if self.has_private_elevator else "No"
        taxed_price = self.price_bil_vnd * 1.10
        print(
            f"[PENTHOUSE] ID: [{self.prop_id}] | Elevator: [{elevator_status}] | "
            f"[{self.address}] | Total Price: [{taxed_price:.2f}]B VND."
        )


def create_market_dashboard():
    return [
        Apartment(201, "Ocean Park, Gia Lam", 3.1, 55, 15),
        Apartment(202, "Masteri West Heights", 4.2, 70, 22),
        Villa(301, "Vinhomes Riverside", 35.0, 300, True),
        Villa(302, "Ecopark Grand", 28.0, 260, False),
        Penthouse(401, "Keangnam Landmark 72", 15.5, 250, True),
        Penthouse(402, "The Matrix One", 12.8, 180, False),
    ]


def log_action(message):
    with LOG_FILE.open("a", encoding="utf-8") as log_file:
        log_file.write(f"{message}\n")


def export_to_json(listings, filename):
    serialized_listings = [
        {**listing.__dict__, "type": type(listing).__name__} for listing in listings
    ]

    with Path(filename).open("w", encoding="utf-8") as json_file:
        json.dump(serialized_listings, json_file, indent=4)

    log_action(f"{len(listings)} listings successfully exported to JSON")


def import_from_json(filename):
    with Path(filename).open("r", encoding="utf-8") as json_file:
        raw_listings = json.load(json_file)

    rehydrated_listings = []

    for item in raw_listings:
        listing_type = item["type"]

        if listing_type == "Apartment":
            rehydrated_listings.append(
                Apartment(
                    item["prop_id"],
                    item["address"],
                    item["price_bil_vnd"],
                    item["sqm"],
                    item["floor_level"],
                )
            )
        elif listing_type == "Villa":
            rehydrated_listings.append(
                Villa(
                    item["prop_id"],
                    item["address"],
                    item["price_bil_vnd"],
                    item["sqm"],
                    item["has_pool"],
                )
            )
        elif listing_type == "Penthouse":
            rehydrated_listings.append(
                Penthouse(
                    item["prop_id"],
                    item["address"],
                    item["price_bil_vnd"],
                    item["sqm"],
                    item["has_private_elevator"],
                )
            )

    return rehydrated_listings


def export_to_csv(listings, filename):
    header = ["id", "address", "price", "sqm", "type"]

    with Path(filename).open("w", newline="", encoding="utf-8") as csv_file:
        writer = csv.writer(csv_file)
        writer.writerow(header)

        for listing in listings:
            writer.writerow(
                [
                    listing.prop_id,
                    listing.address,
                    listing.price_bil_vnd,
                    listing.sqm,
                    type(listing).__name__,
                ]
            )

    log_action(f"{len(listings)} listings successfully exported to CSV")


def parse_yes_no(raw_value):
    normalized = raw_value.strip().lower()
    if normalized in {"yes", "y", "true", "1"}:
        return True
    if normalized in {"no", "n", "false", "0"}:
        return False
    raise ValueError("Please enter yes or no.")


def get_next_prop_id(listings):
    return max(listing.prop_id for listing in listings) + 1


def add_property_from_input(listings):
    while True:
        try:
            property_type = input("Enter property type (Apartment/Villa/Penthouse): ").strip()
            address = input("Enter address: ").strip()
            price_bil_vnd = float(input("Enter price in billion VND: ").strip())
            sqm = float(input("Enter area in sqm: ").strip())
            new_prop_id = get_next_prop_id(listings)

            if property_type.lower() == "apartment":
                floor_level = int(input("Enter floor level: ").strip())
                new_property = Apartment(new_prop_id, address, price_bil_vnd, sqm, floor_level)
            elif property_type.lower() == "villa":
                has_pool = parse_yes_no(input("Has pool? (yes/no): ").strip())
                new_property = Villa(new_prop_id, address, price_bil_vnd, sqm, has_pool)
            elif property_type.lower() == "penthouse":
                has_private_elevator = parse_yes_no(
                    input("Has private elevator? (yes/no): ").strip()
                )
                new_property = Penthouse(
                    new_prop_id,
                    address,
                    price_bil_vnd,
                    sqm,
                    has_private_elevator,
                )
            else:
                print("--- Error: Property type must be Apartment, Villa, or Penthouse. ---")
                continue

            listings.append(new_property)
            print(f"--- System: New property added with ID [{new_prop_id}] ---")
            return new_property

        except ValueError:
            print("--- Error: Invalid numeric input detected. Please re-enter the data. ---")


def verify_integrity(original_list, imported_list):
    same_length = len(original_list) == len(imported_list)
    same_ids = all(
        original.prop_id == imported.prop_id
        for original, imported in zip(original_list, imported_list)
    )

    if same_length and same_ids:
        print("Data Integrity Verified")
    else:
        print("Data Integrity Check Failed")


def reset_output_files():
    for output_file in (JSON_FILE, CSV_FILE, LOG_FILE):
        if output_file.exists():
            output_file.unlink()


def show_file_contents(file_path, title):
    print(title)
    print(file_path.read_text(encoding="utf-8"))


def run_input_demo(listings):
    simulated_inputs = [
        "Apartment",
        "Sunshine City",
        "Ten",
        "Apartment",
        "Sunshine City",
        "6.8",
        "85",
        "18",
    ]

    with patch("builtins.input", side_effect=simulated_inputs):
        add_property_from_input(listings)


def main():
    reset_output_files()
    market_dashboard = create_market_dashboard()

    print("STEP 1: JSON Export")
    export_to_json(market_dashboard, JSON_FILE)
    show_file_contents(JSON_FILE, "listings.json content:")

    print("STEP 2: JSON Import and Rehydration")
    imported_listings = import_from_json(JSON_FILE)
    for listing in imported_listings:
        print(type(listing))

    print("\nSTEP 3: CSV Export")
    export_to_csv(market_dashboard, CSV_FILE)
    show_file_contents(CSV_FILE, "market_report.csv content:")

    print("STEP 4: Input Validation Demo")
    run_input_demo(market_dashboard)

    print("\nSTEP 5: System Audit Log")
    show_file_contents(LOG_FILE, "system.log content:")

    print("STEP 6: Data Integrity Check")
    verify_integrity(create_market_dashboard(), imported_listings)


if __name__ == "__main__":
    main()
