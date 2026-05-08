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

    def is_initialized(self):
        required_attributes = ("prop_id", "address", "price_bil_vnd", "sqm")
        return all(hasattr(self, attribute) for attribute in required_attributes)

    def get_price_per_sqm(self):
        return self.price_bil_vnd / self.sqm

    def display_metrics(self):
        if not self.is_initialized():
            print("--- Error: Cannot display metrics for an invalid property. ---")
            return

        print(
            f"ID: [{self.prop_id}] | Listing: [{self.address}] | "
            f"Price: [{self.get_price_per_sqm():.4f}] Billion VND / sqm."
        )

    def is_affordable(self, budget):
        if not self.is_initialized():
            return False
        return self.price_bil_vnd <= budget

    def update_price(self, new_price):
        if (
            not self.is_initialized()
            or not isinstance(new_price, (int, float))
            or new_price <= 0
        ):
            print("--- Error: Price update failed. New price must be positive. ---")
            return

        self.price_bil_vnd = new_price
        print(
            f"--- System: ID [{self.prop_id}] price updated to "
            f"[{self.price_bil_vnd}]B VND ---"
        )

    def is_larger_than(self, other_property):
        if not isinstance(other_property, Property):
            return False

        if not self.is_initialized() or not other_property.is_initialized():
            return False

        return self.sqm > other_property.sqm


def underline(text):
    return f"\033[4m{text}\033[0m"


def show_introspection(target_property):
    custom_methods = {
        "__init__",
        "display_metrics",
        "get_price_per_sqm",
        "is_affordable",
        "update_price",
        "is_larger_than",
        "is_initialized",
    }

    print("type(target_property):")
    print(type(target_property))

    print("\ndir(target_property):")
    formatted_dir = [
        underline(name) if name in custom_methods else name for name in dir(target_property)
    ]
    print(formatted_dir)
    print("Underlined items are the methods written for this lab.")

    print("\ntarget_property.__dict__:")
    print(target_property.__dict__)


def main():
    print("STEP 1: Constructor Validation")
    property_a = Property(101, "12A Cau Giay St", 4.5, 65)
    Property(102, "Unknown Alley", -1.0, 0)

    print("\nSTEP 2: Analytical Methods")
    property_a.display_metrics()
    print(f"Affordable within 5.0B budget? [{property_a.is_affordable(5.0)}]")

    print("\nSTEP 3: Iterative Analysis")
    mock_database = [
        Property(103, "88 Tay Ho Rd", 12.0, 120),
        Property(104, "5 Nguyen Trai", 3.2, 50),
        Property(101, "12A Cau Giay St", 4.5, 65),
    ]

    for property_item in mock_database:
        property_item.display_metrics()

    print("\nSTEP 4: Dynamic State Modification")
    for property_item in mock_database:
        increased_price = round(property_item.price_bil_vnd * 1.10, 2)
        property_item.update_price(increased_price)

    print("Updated metrics check:")
    mock_database[0].display_metrics()

    print("\nSTEP 5: Comparative Logic")
    print(
        f"Is ID {mock_database[0].prop_id} larger than ID "
        f"{mock_database[1].prop_id}? "
        f"[{mock_database[0].is_larger_than(mock_database[1])}]"
    )

    print("\nSTEP 6: Deep Introspection")
    show_introspection(mock_database[2])


if __name__ == "__main__":
    main()
