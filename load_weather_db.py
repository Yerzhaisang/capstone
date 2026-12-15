"""Import the raw and cleaned weather CSVs into separate SQLite tables."""

import argparse
import csv
from pathlib import Path
import sqlite3

RAW_COLUMNS = ("city", "condition", "country", "href", "local_time",
               "temperature", "wind", "scraped_at_utc")
CLEAN_COLUMNS = ("city", "country", "condition", "temperature_c", "wind_kmh",
                 "local_time", "city_weather_url", "scraped_at_utc")

RAW_SCHEMA = """
CREATE TABLE IF NOT EXISTS weather_raw (
    city TEXT,
    condition TEXT,
    country TEXT,
    href TEXT,
    local_time TEXT,
    temperature TEXT,
    wind TEXT,
    scraped_at_utc TEXT
)
"""
CLEAN_SCHEMA = """
CREATE TABLE IF NOT EXISTS weather_clean (
    city TEXT NOT NULL,
    country TEXT NOT NULL,
    condition TEXT,
    temperature_c REAL,
    wind_kmh REAL,
    local_time TEXT,
    city_weather_url TEXT NOT NULL PRIMARY KEY,
    scraped_at_utc TEXT NOT NULL
)
"""


def read_rows(path, columns):
    with path.open(encoding="utf-8", newline="") as source:
        reader = csv.DictReader(source)
        if sorted(reader.fieldnames or []) != sorted(columns):
            raise ValueError(f"{path}: unexpected CSV columns.")

        rows = []
        for row in reader:
            if None in row or None in row.values():
                raise ValueError(f"{path}:{reader.line_num}: incorrect number of fields.")
            rows.append(tuple(row[column] for column in columns))
        return rows


def clean_row(row):
    city, country, condition, temp, wind, local_time, url, scraped_at = row
    return (
        city, country, condition or None,
        float(temp) if temp else None, float(wind) if wind else None,
        local_time or None, url, scraped_at,
    )


def load_database(raw_path, clean_path, database_path):
    raw = read_rows(raw_path, RAW_COLUMNS)
    cleaned = [clean_row(row) for row in read_rows(clean_path, CLEAN_COLUMNS)]

    # Replace both snapshots in one transaction so a failed import preserves both tables.
    connection = sqlite3.connect(database_path)
    try:
        with connection:
            connection.execute("BEGIN")
            connection.execute(RAW_SCHEMA)
            connection.execute(CLEAN_SCHEMA)
            connection.execute("DELETE FROM weather_raw")
            connection.execute("DELETE FROM weather_clean")
            connection.executemany(
                "INSERT INTO weather_raw VALUES (?, ?, ?, ?, ?, ?, ?, ?)", raw
            )
            connection.executemany(
                "INSERT INTO weather_clean VALUES (?, ?, ?, ?, ?, ?, ?, ?)", cleaned
            )
    finally:
        connection.close()
    return len(raw), len(cleaned)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--raw", type=Path, default=Path("weather_raw.csv"))
    parser.add_argument("--clean", type=Path, default=Path("weather.csv"))
    parser.add_argument("--db", type=Path, default=Path("weather.sqlite"))
    args = parser.parse_args()

    try:
        raw_count, clean_count = load_database(args.raw, args.clean, args.db)
    except (OSError, ValueError, csv.Error, sqlite3.Error) as error:
        parser.exit(1, f"Database import failed: {error}\n")
    print(f"Imported {raw_count} raw rows and {clean_count} cleaned rows into {args.db}")


if __name__ == "__main__":
    main()
