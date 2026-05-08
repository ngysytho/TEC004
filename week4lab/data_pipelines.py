from functools import reduce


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

    def calculate_maintenance(self):
        return self.price_bil_vnd * 0.0005

    def display_listing(self):
        pool_status = "Yes" if self.has_pool else "No"
        print(
            f"[VILLA] ID: [{self.prop_id}] | [{self.address}] | "
            f"[{self.price_bil_vnd}]B VND | Pool: [{pool_status}] | "
            f"Monthly Maintenance: [{self.calculate_maintenance():.4f}]B VND."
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


def show_best_value_properties(listings):
    print("STEP 1: Best Value Properties")
    best_value_properties = filter(
        lambda property_item: property_item.price_bil_vnd < 10.0 and property_item.sqm > 60,
        listings,
    )

    for property_item in best_value_properties:
        property_item.display_listing()


def show_analysis_list(listings):
    print("\nSTEP 2: Analysis List")
    analysis_list = map(
        lambda property_item: (
            f"[ID: {property_item.prop_id}] at [{property_item.address}] | "
            f"Unit Price: [{property_item.price_bil_vnd / property_item.sqm:.4f}]B per sqm"
        ),
        listings,
    )

    for item in analysis_list:
        print(item)


def show_market_leader(listings):
    print("\nSTEP 3: Market Leader")
    most_expensive_property = reduce(
        lambda property_a, property_b: (
            property_a
            if property_a.price_bil_vnd > property_b.price_bil_vnd
            else property_b
        ),
        listings,
    )

    print("Most expensive property:")
    most_expensive_property.display_listing()


def show_sorted_by_size(listings):
    print("\nSTEP 4: Sorted By Size")
    sorted_by_size = sorted(listings, key=lambda property_item: property_item.sqm, reverse=True)

    for property_item in sorted_by_size:
        print(
            f"ID: [{property_item.prop_id}] | Address: [{property_item.address}] | "
            f"SQM: [{property_item.sqm}]"
        )


def make_currency_converter(exchange_rate):
    def convert_price(price_bil_vnd):
        return (price_bil_vnd * 1_000_000_000) / exchange_rate

    return convert_price


def show_currency_conversions():
    print("\nSTEP 5: Currency Converter Factory")
    penthouse = Penthouse(401, "Keangnam Landmark 72", 15.5, 250, True)
    to_usd = make_currency_converter(25000)
    to_euro = make_currency_converter(27000)

    print(f"Penthouse price in USD: [{to_usd(penthouse.price_bil_vnd):,.2f}]")
    print(f"Penthouse price in EURO: [{to_euro(penthouse.price_bil_vnd):,.2f}]")


def show_projected_market(listings):
    print("\nSTEP 6: Projected Market")
    projected_market = [
        {"ID": property_item.prop_id, "Taxed_Price": round(property_item.price_bil_vnd * 1.1, 2)}
        for property_item in listings
        if isinstance(property_item, (Apartment, Penthouse))
    ]

    print(projected_market)


def audit_log(func):
    def wrapper(*args, **kwargs):
        print(f"[LOG] Executing: {func.__name__}...")
        result = func(*args, **kwargs)
        print(f"[LOG] {func.__name__} complete.")
        return result

    return wrapper


@audit_log
def update_listing_status(prop_id, status):
    print(f"Property [{prop_id}] status updated to: [{status}]")


def show_audit_tracker():
    print("\nSTEP 7: Audit Tracker")
    update_listing_status(402, "SOLD")


def main():
    market_dashboard = create_market_dashboard()
    show_best_value_properties(market_dashboard)
    show_analysis_list(market_dashboard)
    show_market_leader(market_dashboard)
    show_sorted_by_size(market_dashboard)
    show_currency_conversions()
    show_projected_market(market_dashboard)
    show_audit_tracker()


if __name__ == "__main__":
    main()
