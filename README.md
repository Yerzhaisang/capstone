# Worldwide Weather Capstone

This project uses Python and Selenium to collect a snapshot of current conditions from [Time and Date’s Weather Around the World](https://www.timeanddate.com/weather/). The scraper reads the default **Worldwide / Most Popular** table and saves one row per city to a CSV. The SQLite importer stores the raw and cleaned snapshots in separate tables. Later stages will support command-line queries and visualize the data in Streamlit.

## Setup

Install Python 3 and Google Chrome. From the project folder, run these commands on macOS or Linux:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

If you already created `.venv`, start with the activation command. On its first run, Selenium may download the Chrome driver automatically.

## Run the scraper

```bash
python scrape_weather.py
```

The scraper opens Chrome in headless mode, waits for the weather table, and writes the scraped values to `weather_raw.csv`. Pandas reads that file into a DataFrame, reports row counts and data quality before and after cleaning, and writes `weather.csv`. Running it again replaces both snapshots. Use `--output` to give the cleaned snapshot a different filename. For example, `weather_new.csv` is paired with `weather_new_raw.csv`.

```bash
python scrape_weather.py --output weather_new.csv
```

## CSV columns

| Column | Description |
| --- | --- |
| `city`, `country` | Location labels from the source table |
| `condition` | Weather description shown by the site |
| `temperature_c` | Temperature in degrees Celsius |
| `wind_kmh` | Wind speed in kilometers per hour |
| `local_time` | Local day and time as displayed for the city |
| `city_weather_url` | Link to the city’s weather page, used to identify duplicate rows |
| `scraped_at_utc` | UTC timestamp when the scraper read the table |

The cleaning step trims extra whitespace, removes rows with missing or invalid location identifiers, and keeps one row per city weather URL. It standardizes temperature and wind units and reports malformed readings separately from unavailable readings. Both are saved as blank cells. Each CSV captures a single point in time.

## Import the snapshots into SQLite

Run the importer from the project folder. It uses the CSVs already in the repository, so you can try it without running Chrome.

```bash
python load_weather_db.py
```

The importer creates `weather.sqlite` with two tables.

| Table | CSV | Contents |
| --- | --- | --- |
| `weather_raw` | `weather_raw.csv` | Original table values, including measurement units and missing-value markers |
| `weather_clean` | `weather.csv` | Cleaned city records, with numeric Celsius and km/h measurements and SQL `NULL` for unavailable readings |

Rerunning the importer replaces both tables’ rows together. To use custom paths, pass `--raw`, `--clean`, and `--db`.

For example, with the SQLite shell installed, you can count cities with a temperature reading by country:

```bash
sqlite3 weather.sqlite "SELECT country, COUNT(temperature_c) AS cities_with_temperature FROM weather_clean GROUP BY country ORDER BY cities_with_temperature DESC LIMIT 5;"
```

## Run the dashboard

Install the project requirements, then start Streamlit from the project folder:

```bash
python -m pip install -r requirements.txt
streamlit run streamlit_app.py
```

The dashboard reads `weather_clean` from `weather.sqlite`. It includes country and temperature filters, a temperature versus wind chart, average temperature by country, a summary of reported conditions, and a table of filtered city records. Missing measurements remain blank and are excluded from calculations that require them.

The country selector and temperature slider filter the metrics, charts, and city table. Hover over chart marks to see additional details.

![Streamlit dashboard showing the country and temperature filters, summary metrics, and three weather visualizations](dashboard_screenshot.png)
