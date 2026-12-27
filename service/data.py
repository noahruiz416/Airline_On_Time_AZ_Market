"""Flights from the BTS on-time feed, the same source as the original project.

BTS publishes one zip per month, roughly two months after the month ends.
"""
import os
import zipfile
from datetime import date
from pathlib import Path

import httpx
import pandas as pd

URL = ("https://transtats.bts.gov/PREZIP/"
       "On_Time_Reporting_Carrier_On_Time_Performance_1987_present_{year}_{month}.zip")
CACHE = Path(os.environ.get("BTS_CACHE", ".cache/bts"))
ORIGINS = ["PHX", "TUS"]
FEATURES = ["DepDelay", "CarrierDelay", "SecurityDelay", "WeatherDelay", "NASDelay",
            "LateAircraftDelay"]
# Known once the plane is in the air. The schedule fields are in minutes and miles.
TAKEOFF_FEATURES = ["DepDelay", "TaxiOut", "CRSElapsedTime", "Distance"]
TARGET = "ArrDelay"


def month_before(year, month):
    return (year, month - 1) if month > 1 else (year - 1, 12)


def latest_month(today=None):
    """The newest (year, month) BTS has published."""
    today = today or date.today()
    candidate = (today.year, today.month)
    for _ in range(8):
        candidate = month_before(*candidate)
        response = httpx.head(URL.format(year=candidate[0], month=candidate[1]), timeout=60)
        if response.status_code == 200:
            return candidate
        if response.status_code != 404:
            response.raise_for_status()
    raise RuntimeError("BTS has no file for any of the last 8 months; has the URL changed?")


def download(year, month):
    path = CACHE / f"{year}_{month}.zip"
    if not path.exists():
        CACHE.mkdir(parents=True, exist_ok=True)
        partial = path.with_suffix(".part")
        with httpx.stream("GET", URL.format(year=year, month=month), timeout=300) as response:
            response.raise_for_status()
            with partial.open("wb") as out:
                for chunk in response.iter_bytes():
                    out.write(chunk)
        # BTS can answer with a web page instead of the file. Do not cache that.
        if not zipfile.is_zipfile(partial):
            partial.unlink()
            raise RuntimeError(f"BTS did not send a zip file for {year}-{month:02d}. Try again later.")
        # Rename last so an interrupted download is never mistaken for a finished one.
        partial.rename(path)
    return path


def arizona_flights(source):
    """PHX and TUS departures that reached their destination, late or not."""
    columns = {"Origin", TARGET, *FEATURES, *TAKEOFF_FEATURES}
    flights = pd.read_csv(source, usecols=lambda name: name in columns)
    # Cancelled and diverted flights have no arrival delay.
    flights = flights[flights["Origin"].isin(ORIGINS)].dropna(subset=[TARGET, *TAKEOFF_FEATURES])
    # BTS leaves the causes blank for arrivals under 15 minutes late.
    return flights.fillna(0).reset_index(drop=True)


def arrived_late(flights):
    """The rest of the filter in SQL_QUERY.sql, for the original model only."""
    return flights[flights[TARGET] > 0]


def load_month(year, month):
    with zipfile.ZipFile(download(year, month)) as archive:
        name = next(n for n in archive.namelist() if n.endswith(".csv"))
        with archive.open(name) as source:
            return arizona_flights(source)
