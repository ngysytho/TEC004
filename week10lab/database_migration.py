import json
import sqlite3
from pathlib import Path


BASE_DIR = Path(__file__).resolve().parent
DATA_FILE = BASE_DIR.parent / "week6lab" / "scraped_data.json"
DB_FILE = BASE_DIR / "housing_market.db"


def setup_database():
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()
    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS listings (
            prop_id INTEGER PRIMARY KEY,
            address TEXT,
            price REAL,
            sqm REAL,
            property_type TEXT
        )
        """
    )
    conn.commit()
    return conn


def ensure_ai_prediction_column():
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()
    existing_columns = {
        row[1] for row in cursor.execute("PRAGMA table_info(listings)").fetchall()
    }

    if "ai_predicted_price" not in existing_columns:
        cursor.execute("ALTER TABLE listings ADD COLUMN ai_predicted_price REAL")
        conn.commit()

    conn.close()


def migrate_data(filepath):
    conn = setup_database()
    cursor = conn.cursor()

    with Path(filepath).open(encoding="utf-8") as json_file:
        listings = json.load(json_file)

    inserted_rows = 0
    for listing in listings:
        cursor.execute(
            """
            INSERT OR IGNORE INTO listings (
                prop_id,
                address,
                price,
                sqm,
                property_type
            )
            VALUES (?, ?, ?, ?, ?)
            """,
            (
                listing["prop_id"],
                listing["address"],
                listing["price_bil_vnd"],
                listing["sqm"],
                listing["property_type"],
            ),
        )
        inserted_rows += cursor.rowcount

    conn.commit()
    print(f"Rows inserted in this run: {inserted_rows}")
    conn.close()


def verify_migration():
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()

    cursor.execute("SELECT COUNT(*) FROM listings")
    total_rows = cursor.fetchone()[0]
    print(f"Total rows in database: {total_rows}")

    cursor.execute("SELECT * FROM listings LIMIT 5")
    sample_rows = cursor.fetchall()
    print("First 5 records:")
    for row in sample_rows:
        print(row)

    conn.close()


def main():
    setup_database().close()
    migrate_data(DATA_FILE)
    verify_migration()


if __name__ == "__main__":
    main()
