import sqlite3
from pathlib import Path

import pandas as pd
import streamlit as st


BASE_DIR = Path(__file__).resolve().parent
DB_FILE = BASE_DIR.parent / "week10lab" / "housing_market.db"


def load_dashboard_data()
    conn = sqlite3.connect(DB_FILE)
    df = pd.read_sql_query("SELECT * FROM listings", conn)
    conn.close()
    return df


def build_filtered_dataframe(df)
    property_types = ["All"] + sorted(
        df["property_type"].dropna().unique().tolist()
    )

    selected_property_type = st.sidebar.selectbox(
        "Filter by property type"
        property_types,
    )

    if selected_property_type == "All"
        filtered_df = df.copy()
    else
        filtered_df = df[
            df["property_type"] == selected_property_type
        ].copy()

    return selected_property_type, filtered_df


def main()
    st.set_page_config(layout="wide")
    st.title("Hanoi Real Estate & AI Market Dashboard")

    df = load_dashboard_data()

    if "ai_predicted_price" not in df.columns:
        df["ai_predicted_price"] = pd.NA

    selected_property_type, filtered_df = build_filtered_dataframe(df)

    filtered_df["price_difference"] = (
        filtered_df["ai_predicted_price"] - filtered_df["price"]
    )

    st.sidebar.write(
        f"Selected property type: {selected_property_type}"
    )

    average_price = filtered_df["price"].mean()

    average_price_display = (
        0.0
        if pd.isna(average_price)
        else round(average_price, 3)
    )

    metric_col_1, metric_col_2 = st.columns(2)

    metric_col_1.metric(
        "Total Properties",
        int(filtered_df.shape[0]),
    )

    metric_col_2.metric(
        "Average Price (Billion VND)",
        average_price_display,
    )

    st.subheader("Database Records")
    st.dataframe(
        filtered_df,
        use_container_width=True,
    )

    st.subheader("AI Price Comparison")

    top_10_df = (
        filtered_df[
            ["prop_id", "price", "ai_predicted_price"]
        ]
        .dropna()
        .head(10)
        .set_index("prop_id")
    )

    st.bar_chart(top_10_df)


if __name__ = "__main__":
    main()