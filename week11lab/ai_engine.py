import os
import sqlite3
import sys
from pathlib import Path

from openai import OpenAI
from openai import OpenAIError


BASE_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = BASE_DIR.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from week10lab.database_migration import ensure_ai_prediction_column


DB_FILE = BASE_DIR.parent / "week10lab" / "housing_market.db"
DEFAULT_MODEL = os.getenv("OPENAI_MODEL", "gpt-5-nano")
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

    predicted_price = current_price * type_multiplier * size_multiplier
    return round(predicted_price, 3)


def predict_market_price(sqm, property_type, current_price, model=DEFAULT_MODEL):
    prompt = build_prediction_prompt(sqm, property_type, current_price)
    api_key = os.getenv("OPENAI_API_KEY")

    if not api_key:
        predicted_price = heuristic_prediction(sqm, property_type, current_price)
        return predicted_price, prompt, "heuristic-fallback"

    try:
        client = OpenAI(api_key=api_key)
        response = client.responses.create(
            model=model,
            input=prompt,
        )
        predicted_price = float(response.output_text.strip())
        return predicted_price, prompt, model
    except (OpenAIError, ValueError):
        predicted_price = heuristic_prediction(sqm, property_type, current_price)
        return predicted_price, prompt, "heuristic-fallback"


def update_ai_predictions(limit=None):
    ensure_ai_prediction_column()
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()

    query = "SELECT prop_id, sqm, property_type, price FROM listings"
    if limit is not None:
        query += f" LIMIT {int(limit)}"

    rows = cursor.execute(query).fetchall()
    print(f"Rows queued for AI prediction: {len(rows)}")

    for prop_id, sqm, property_type, current_price in rows:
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
        print(
            f"Saved AI prediction | prop_id={prop_id} | "
            f"predicted={predicted_price} | source={source}"
        )

    conn.commit()
    conn.close()
    print("AI predictions saved to database.")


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

    update_ai_predictions()


if __name__ == "__main__":
    main()
