"""Interactive dashboard for the worldwide weather SQLite snapshot."""

from pathlib import Path
import sqlite3

import pandas as pd
import plotly.express as px
import streamlit as st


DATABASE_PATH = Path(__file__).with_name("weather.sqlite")


@st.cache_data
def load_weather(database_path):
    """Load the cleaned weather table from SQLite."""
    with sqlite3.connect(database_path) as connection:
        return pd.read_sql_query(
            """SELECT city, country, condition, temperature_c, wind_kmh,
                      local_time, city_weather_url, scraped_at_utc
               FROM weather_clean""",
            connection,
        )


st.set_page_config(page_title="Worldwide Weather", page_icon="🌦️", layout="wide")
st.title("Weather Around the World")
st.caption("Explore current conditions from the latest saved worldwide weather snapshot.")

if not DATABASE_PATH.exists():
    st.error("weather.sqlite is missing. Run `python load_weather_db.py` first.")
    st.stop()

try:
    weather = load_weather(str(DATABASE_PATH))
except (sqlite3.Error, pd.errors.DatabaseError) as error:
    st.error(f"Could not read weather.sqlite: {error}")
    st.stop()

if weather.empty:
    st.warning("The weather_clean table is empty. Load the CSV snapshots into SQLite first.")
    st.stop()

weather["temperature_c"] = pd.to_numeric(weather["temperature_c"], errors="coerce")
weather["wind_kmh"] = pd.to_numeric(weather["wind_kmh"], errors="coerce")
weather["condition"] = weather["condition"].fillna("Condition unavailable")
weather["country"] = weather["country"].fillna("Country unavailable")

with st.sidebar:
    st.header("Filters")
    countries = sorted(weather["country"].unique())
    selected_countries = st.multiselect("Countries", countries, default=countries)
    temperatures = weather["temperature_c"].dropna()
    if not temperatures.empty:
        low, high = float(temperatures.min()), float(temperatures.max())
        if low < high:
            temperature_range = st.slider(
                "Temperature (°C)", min_value=low, max_value=high,
                value=(low, high), step=1.0,
            )
        else:
            temperature_range = (low, high)
            st.caption(f"Available temperature: {low:.1f} °C")
    else:
        temperature_range = None

filtered = weather[weather["country"].isin(selected_countries)].copy()
if temperature_range is not None:
    filtered = filtered[
        filtered["temperature_c"].isna()
        | filtered["temperature_c"].between(*temperature_range)
    ]

if filtered.empty:
    st.info("No cities match these filters. Adjust the selections in the sidebar.")
    st.stop()

temperature_count = filtered["temperature_c"].notna().sum()
average_temperature = filtered["temperature_c"].mean()
average_label = "—" if pd.isna(average_temperature) else f"{average_temperature:.1f} °C"
first_scrape = filtered["scraped_at_utc"].dropna()
snapshot_label = first_scrape.iloc[0] if not first_scrape.empty else "Unavailable"

metric_one, metric_two, metric_three = st.columns(3)
metric_one.metric("Cities shown", f"{len(filtered)}")
metric_two.metric("Average temperature", average_label, help=f"Based on {temperature_count} cities with readings")
metric_three.metric("Snapshot time (UTC)", snapshot_label)

st.subheader("Temperature and wind by city")
scatter_data = filtered.dropna(subset=["temperature_c", "wind_kmh"])
if scatter_data.empty:
    st.info("No cities in this selection have both temperature and wind readings.")
else:
    figure = px.scatter(
        scatter_data,
        x="temperature_c",
        y="wind_kmh",
        color="country",
        hover_name="city",
        hover_data={"condition": True, "temperature_c": ":.1f", "wind_kmh": ":.1f"},
        labels={"temperature_c": "Temperature (°C)", "wind_kmh": "Wind speed (km/h)", "country": "Country"},
    )
    figure.update_layout(legend_title_text="Country", margin=dict(l=12, r=12, t=20, b=12))
    st.plotly_chart(figure, use_container_width=True)

left_chart, right_chart = st.columns(2)
with left_chart:
    st.subheader("Average temperature by country")
    country_summary = (
        filtered.dropna(subset=["temperature_c"])
        .groupby("country", as_index=False)["temperature_c"].mean()
        .sort_values("temperature_c")
    )
    if country_summary.empty:
        st.info("No temperature readings are available for this selection.")
    else:
        figure = px.bar(
            country_summary,
            x="temperature_c", y="country", orientation="h",
            labels={"temperature_c": "Average temperature (°C)", "country": "Country"},
            color="temperature_c", color_continuous_scale="RdYlBu_r",
        )
        figure.update_layout(coloraxis_showscale=False, margin=dict(l=12, r=12, t=12, b=12))
        st.plotly_chart(figure, use_container_width=True)

with right_chart:
    st.subheader("Reported conditions")
    condition_summary = (
        filtered.groupby("condition", as_index=False).size()
        .sort_values("size", ascending=False).head(12)
    )
    figure = px.bar(
        condition_summary, x="size", y="condition", orientation="h",
        labels={"size": "Cities", "condition": "Condition"},
        color="size", color_continuous_scale="Teal",
    )
    figure.update_layout(yaxis={"categoryorder": "total ascending"}, coloraxis_showscale=False,
                         margin=dict(l=12, r=12, t=12, b=12))
    st.plotly_chart(figure, use_container_width=True)

with st.expander("View city records"):
    st.dataframe(
        filtered[["city", "country", "condition", "temperature_c", "wind_kmh", "local_time"]]
        .sort_values(["country", "city"]),
        use_container_width=True,
        hide_index=True,
    )
    st.caption("Missing measurements remain blank because the source had no reading for that city.")
