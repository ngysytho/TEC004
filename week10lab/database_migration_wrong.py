import json
import sqlite3
import pandas as pd
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
# Make sure this path correctly points to your JSON file from Week 6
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

    try:
        with Path(filepath).open(encoding="utf-8") as json_file:
            listings = json.load(json_file)
    except FileNotFoundError:
        print(f" ERROR: File not found at {filepath}. Please check the path!")
        return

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
    print(f"-> Migration successful. Rows inserted in this run: {inserted_rows}")
    conn.close()


def verify_migration():
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()

    cursor.execute("SELECT COUNT(*) FROM listings")
    total_rows = cursor.fetchone()[0]
    print(f"-> Total rows in database: {total_rows}")

    cursor.execute("SELECT * FROM listings LIMIT 5")
    sample_rows = cursor.fetchall()
    print("-> First 5 records:")
    for row in sample_rows:
        print(f"   {row}")

    conn.close()


def refactor_pandas_analysis():
    conn = sqlite3.connect(DB_FILE)
    # Load data directly from the database into the DataFrame
    df = pd.read_sql_query("SELECT * FROM listings", conn, index_col='prop_id')
    print("-> All data loaded via Pandas (first 5 rows):")
    print(df.head())
    conn.close()


def sql_powered_pandas():
    conn = sqlite3.connect(DB_FILE)
    # Target SQL query: Filter the data on the DB side before Pandas receives it
    query_premium = """
        SELECT * 
        FROM listings 
        WHERE property_type = 'Villa' AND price > 10.0
    """
    df_villas = pd.read_sql_query(query_premium, conn, index_col='prop_id')
    print("-> Filtered DataFrame directly from SQL (Villa & Price > 10.0):")
    print(df_villas.head())
    conn.close()


def main():
    print("\n" + "="*60)
    print(" STEP 1: DATABASE SETUP & SCHEMA CREATION")
    print("="*60)
    setup_database().close()
    print(f"-> Successfully created/connected to database: {DB_FILE.name}")
    print("-> 'listings' table is ready.\n")


    print("="*60)
    print(" STEP 2: THE DATA MIGRATION SCRIPT (JSON to SQLite)")
    print("="*60)
    print(f"-> Reading data from: {DATA_FILE.name} ...")
    migrate_data(DATA_FILE)
    print()


    print("="*60)
    print(" STEP 3: VERIFYING THE MIGRATION")
    print("="*60)
    verify_migration()
    print()


    print("="*60)
    print(" STEP 4: REFACTORING THE PANDAS ANALYSIS SCRIPT")
    print("="*60)
    refactor_pandas_analysis()
    print()


    print("="*60)
    print(" STEP 5: SQL-POWERED PANDAS (Pushing Logic to the DB)")
    print("="*60)
    sql_powered_pandas()
    print("="*60 + "\n")


if __name__ == "__main__":
    main()