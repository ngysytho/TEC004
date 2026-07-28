import os
import sqlite3
import sys
from pathlib import Path

from dotenv import load_dotenv
from google import genai
from google.genai import errors


BASE_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = BASE_DIR.parent

load_dotenv(BASE_DIR / ".env")

if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from week10lab.database_migration import ensure_ai_prediction_column


DB_FILE = PROJECT_ROOT / "week10lab" / "housing_market.db"
DEFAULT_MODEL = os.getenv(
    "GEMINI_MODEL",
    "gemini-2.5-flash-lite",
)

PROPERTY_TYPE_MULTIPLIERS = {
    "Land": 1.08,
    "House": 1.05,
    "Villa": 1.12,
    "Apartment": 0.97,
    "Shophouse": 1.10,
}


def build_prediction_prompt(sqm, property_type, current_price):
    return (
        "Act as a Hanoi real estate expert. "
        f"A {property_type} has an area of {sqm} sqm and is listed at "
        f"{current_price} Billion VND. Based on general market trends, "
        "predict a fair market price. Return ONLY a single float number "
        "representing your predicted price in Billions VND. Do not include text."
    )


def heuristic_prediction(sqm, property_type, current_price):
    type_multiplier = PROPERTY_TYPE_MULTIPLIERS.get(property_type, 1.0)

    if sqm < 40:
        size_multiplier = 1.04
    elif sqm <= 100:
        size_multiplier = 1.01
    elif sqm <= 200:
        size_multiplier = 0.99
    else:
        size_multiplier = 0.96

    predicted_price = (
        float(current_price)
        * type_multiplier
        * size_multiplier
    )

    return round(predicted_price, 3)


def predict_market_price(
    sqm,
    property_type,
    current_price,
    model=DEFAULT_MODEL,
):
    prompt = build_prediction_prompt(
        sqm=sqm,
        property_type=property_type,
        current_price=current_price,
    )

    api_key = (
        os.getenv("GEMINI_API_KEY")
        or os.getenv("GOOGLE_API_KEY")
    )

    if not api_key:
        predicted_price = heuristic_prediction(
            sqm=sqm,
            property_type=property_type,
            current_price=current_price,
        )

        return predicted_price, prompt, "heuristic-fallback"

    try:
        client = genai.Client(api_key=api_key)

        response = client.models.generate_content(
            model=model,
            contents=prompt,
        )

        output_text = (response.text or "").strip()
        predicted_price = float(output_text)

        return round(predicted_price, 3), prompt, model

    except (errors.APIError, ValueError, TypeError) as error:
        print(f"Gemini API error: {error}")
        print("Using heuristic fallback.")

        predicted_price = heuristic_prediction(
            sqm=sqm,
            property_type=property_type,
            current_price=current_price,
        )

        return predicted_price, prompt, "heuristic-fallback"


def update_ai_predictions(limit=30):
    ensure_ai_prediction_column()

    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()

    try:
        query = """
            SELECT prop_id, sqm, property_type, price
            FROM listings
            WHERE ai_predicted_price IS NULL
            ORDER BY prop_id
            LIMIT ?
        """

        rows = cursor.execute(
            query,
            (int(limit),),
        ).fetchall()

        print(f"\nRows queued for AI prediction: {len(rows)}")

        if not rows:
            print("No properties require AI predictions.")
            return

        completed_count = 0

        for prop_id, sqm, property_type, current_price in rows:
            if sqm is None or current_price is None:
                print(
                    f"Skipped property | prop_id={prop_id} | "
                    "reason=missing sqm or price"
                )
                continue

            predicted_price, _, source = predict_market_price(
                sqm=sqm,
                property_type=property_type,
                current_price=current_price,
            )

            cursor.execute(
                """
                UPDATE listings
                SET ai_predicted_price = ?
                WHERE prop_id = ?
                """,
                (predicted_price, prop_id),
            )

            conn.commit()
            completed_count += 1

            print(
                f"Saved AI prediction | "
                f"prop_id={prop_id} | "
                f"predicted={predicted_price} | "
                f"source={source}"
            )

        print(
            f"\nAI predictions saved to database. "
            f"Updated records: {completed_count}"
        )

    except KeyboardInterrupt:
        print("\nPrediction process stopped by the user.")
        print("Previously completed predictions remain saved.")

    except sqlite3.Error as error:
        print(f"\nDatabase error: {error}")

    finally:
        conn.close()
        print("Database connection closed.")


def main():
    predicted_price, prompt, source = predict_market_price(
        sqm=85,
        property_type="Villa",
        current_price=16.5,
    )

    print("Dynamic prompt:")
    print(prompt)
    print(f"\nPredicted price: {predicted_price}")
    print(f"Prediction source: {source}")

    update_ai_predictions(limit=30)


if __name__ == "__main__":
    main()