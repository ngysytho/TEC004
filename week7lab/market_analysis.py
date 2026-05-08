import io
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd


BASE_DIR = Path(__file__).resolve().parent
DATA_FILE = BASE_DIR.parent / "week6lab" / "scraped_data.json"
SEGMENT_BAR_FILE = BASE_DIR / "segment_bar.png"
SCATTER_FILE = BASE_DIR / "sqm_price_scatter.png"


def load_market_data(file_path):
    df = pd.read_json(file_path)
    df = df.set_index("prop_id")
    return df


def print_dataframe_info(df):
    print("STEP 1: DataFrame Head")
    print(df.head())

    print("\nSTEP 1: DataFrame Info")
    buffer = io.StringIO()
    df.info(buf=buffer)
    print(buffer.getvalue())


def label_market_segment(price_bil_vnd):
    if price_bil_vnd < 3.0:
        return "Value"
    if price_bil_vnd <= 10.0:
        return "Standard"
    return "Premium"


def add_engineered_columns(df):
    df["unit_price_mil"] = (df["price_bil_vnd"] * 1000) / df["sqm"]
    df["market_segment"] = df["price_bil_vnd"].apply(label_market_segment)
    return df


def print_engineered_preview(df):
    print("STEP 2: Engineered Columns Preview")
    print(df[["address", "unit_price_mil", "market_segment"]].head(10))


def print_descriptive_statistics(df):
    print("\nSTEP 3: Descriptive Statistics")
    print(df[["price_bil_vnd", "sqm", "unit_price_mil"]].describe())

    highest_unit_price_id = df["unit_price_mil"].idxmax()
    print("\nHighest Unit Price Property:")
    print(df.loc[highest_unit_price_id])

    total_market_value = df["price_bil_vnd"].sum()
    print(f"\nTotal Market Value: {total_market_value:.3f}B VND")


def build_grouped_summary(df):
    grouped_summary = (
        df.groupby("property_type")
        .agg(
            average_unit_price_mil=("unit_price_mil", "mean"),
            listing_count=("property_type", "count"),
        )
        .sort_values("average_unit_price_mil", ascending=False)
    )
    return grouped_summary


def build_premium_large_homes(df):
    return df[(df["market_segment"] == "Premium") & (df["sqm"] > 100)]


def print_segmentation_outputs(grouped_summary, premium_large_homes):
    print("\nSTEP 4: Grouped Summary")
    print(grouped_summary)

    print("\nSTEP 4: premium_large_homes Preview")
    print(premium_large_homes.head(5))


def save_segment_bar_chart(df):
    plt.figure(figsize=(8, 5))
    df["market_segment"].value_counts().plot(kind="bar", color=["#3b82f6", "#10b981", "#f59e0b"])
    plt.title("Property Count by Market Segment")
    plt.xlabel("Market Segment")
    plt.ylabel("Number of Properties")
    plt.tight_layout()
    plt.savefig(SEGMENT_BAR_FILE)
    plt.close()


def save_sqm_price_scatter(df):
    ax = df.plot.scatter(
        x="sqm",
        y="price_bil_vnd",
        figsize=(8, 5),
        color="#ef4444",
        title="Price vs Square Meter"
    )
    ax.set_xlabel("Square Meter (sqm)")
    ax.set_ylabel("Price (Billion VND)")
    plt.tight_layout()
    plt.savefig(SCATTER_FILE)
    plt.close()


def main():
    df = load_market_data(DATA_FILE)
    print_dataframe_info(df)

    df = add_engineered_columns(df)
    print_engineered_preview(df)
    print_descriptive_statistics(df)

    grouped_summary = build_grouped_summary(df)
    premium_large_homes = build_premium_large_homes(df)
    print_segmentation_outputs(grouped_summary, premium_large_homes)

    print("\nSTEP 5: Saving Plots")
    save_segment_bar_chart(df)
    save_sqm_price_scatter(df)
    print(f"Saved: {SEGMENT_BAR_FILE.name}")
    print(f"Saved: {SCATTER_FILE.name}")


if __name__ == "__main__":
    main()
