class Property:
    def __init__(self, prop_id, address, price_bil_vnd, sqm):
        is_valid = (
            isinstance(prop_id, (int, float))
            and isinstance(price_bil_vnd, (int, float))
            and isinstance(sqm, (int, float))
            and prop_id > 0
            and price_bil_vnd > 0
            and sqm > 0
        )

        if not is_valid:
            print(
                f"--- Error: Invalid data for ID [{prop_id}] at [{address}]. "
                "Values must be positive. ---"
            )
            return

        self.prop_id = prop_id
        self.address = address
        self.price_bil_vnd = price_bil_vnd
        self.sqm = sqm

        print(
            f"--- System: [ID: {self.prop_id}] at [{self.address}] "
            "successfully constructed ---"
        )


class Apartment(Property):
    def __init__(self, prop_id, address, price, sqm, floor_level):
        super().__init__(prop_id, address, price, sqm)
        self.floor_level = floor_level

    def get_actual_area(self):
        return self.sqm * 1.05

    def display_listing(self):
        print(
            f"[APT] ID: [{self.prop_id}] | Floor [{self.floor_level}] | "
            f"[{self.address}] | [{self.price_bil_vnd}]B VND | "
            f"Area: [{self.get_actual_area():.2f}] sqm."
        )


class Villa(Property):
    def __init__(self, prop_id, address, price, sqm, has_pool):
        super().__init__(prop_id, address, price, sqm)
        self.has_pool = has_pool

    def calculate_maintenance(self):
        return self.price_bil_vnd * 0.0005

    def add_pool(self):
        self.has_pool = True
        print(f"--- System: Villa [{self.prop_id}] now has a pool. ---")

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

    def get_taxed_price(self):
        return self.price_bil_vnd * 1.10

    def display_listing(self):
        elevator_status = "Yes" if self.has_private_elevator else "No"
        print(
            f"[PENTHOUSE] ID: [{self.prop_id}] | Elevator: [{elevator_status}] | "
            f"[{self.address}] | Total Price: [{self.get_taxed_price():.2f}]B VND."
        )


def generate_market_report(listings):
    for listing in listings:
        listing.display_listing()

    total_market_value = sum(listing.price_bil_vnd for listing in listings)
    print(f"Total Market Value: [{total_market_value:.2f}]B VND")


def villa_inspection(listings):
    for listing in listings:
        if isinstance(listing, Villa):
            print(f"--- Inspection Required for Pool at Property [{listing.prop_id}] ---")
        else:
            print(f"--- Property [{listing.prop_id}] does not require pool inspection ---")


def main():
    print("STEP 1: Apartment Inheritance")
    apartment = Apartment(201, "Ocean Park, Gia Lam", 3.1, 55, 15)
    apartment.display_listing()

    print("\nSTEP 2: Villa Maintenance")
    villa = Villa(301, "Vinhomes Riverside", 35.0, 300, True)
    villa.display_listing()

    print("\nSTEP 3: Penthouse Luxury Tax")
    penthouse = Penthouse(401, "Keangnam Landmark 72", 15.5, 250, True)
    penthouse.display_listing()

    print("\nSTEP 4: Market Dashboard")
    market_dashboard = [
        Apartment(201, "Ocean Park, Gia Lam", 3.1, 55, 15),
        Apartment(202, "Masteri West Heights", 4.2, 70, 22),
        Villa(301, "Vinhomes Riverside", 35.0, 300, True),
        Villa(302, "Ecopark Grand", 28.0, 260, False),
        Penthouse(401, "Keangnam Landmark 72", 15.5, 250, True),
        Penthouse(402, "The Matrix One", 12.8, 180, False),
    ]
    generate_market_report(market_dashboard)

    print("\nSTEP 5: Villa Inspection")
    villa_inspection(market_dashboard)

    print("\nSTEP 6: Renovation Update")
    villa_without_pool = None
    for listing in market_dashboard:
        if isinstance(listing, Villa) and not listing.has_pool:
            villa_without_pool = listing
            break

    if villa_without_pool is not None:
        print("Before renovation:")
        villa_without_pool.display_listing()
        villa_without_pool.add_pool()
        print("After renovation:")
        villa_without_pool.display_listing()


if __name__ == "__main__":
    main()
