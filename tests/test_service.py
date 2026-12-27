import io
from datetime import date

import httpx
import numpy as np
import pandas as pd
import pytest
from fastapi.testclient import TestClient

from service import data
from service.app import MODEL, app
from service.train import fit

client = TestClient(app)


def test_filter_matches_the_original_query():
    csv = io.StringIO(
        "FlightDate,Origin,ArrDelay,DepDelay,CarrierDelay,WeatherDelay,NASDelay,SecurityDelay,LateAircraftDelay\n"
        "2026-01-01,PHX,20,25,20,0,0,0,0\n"
        "2026-01-01,TUS,5,8,,,,,\n"
        "2026-01-01,PHX,-3,0,,,,,\n"
        "2026-01-01,LAX,40,40,40,0,0,0,0\n")
    flights = data.delayed_arizona_flights(csv)
    assert list(flights["Origin"]) == ["PHX", "TUS"]
    assert flights["CarrierDelay"].tolist() == [20, 0]


def test_latest_month_skips_unpublished_months(monkeypatch):
    def head(url, timeout):
        found = url.endswith("_2025_12.zip")
        return httpx.Response(200 if found else 404, request=httpx.Request("HEAD", url))
    monkeypatch.setattr(httpx, "head", head)
    assert data.latest_month(date(2026, 2, 10)) == (2025, 12)


def test_fit_recovers_known_weights():
    rng = np.random.default_rng(0)
    frame = pd.DataFrame(rng.uniform(0, 60, (200, 6)), columns=data.FEATURES)
    frame["ArrDelay"] = 3 + 0.5 * frame["DepDelay"] + 0.4 * frame["NASDelay"]
    result = fit(frame, frame)
    assert result["intercept"] == pytest.approx(3)
    assert result["coefficients"]["NASDelay"] == pytest.approx(0.4)


def test_predict_uses_the_published_weights():
    body = client.post("/predict", json={"DepDelay": 30, "CarrierDelay": 25}).json()
    weights = MODEL["coefficients"]
    expected = MODEL["intercept"] + 30 * weights["DepDelay"] + 25 * weights["CarrierDelay"]
    assert body["predicted_arrival_delay_minutes"] == pytest.approx(expected, abs=0.06)


@pytest.mark.parametrize("payload", [{}, {"DepDelay": 5, "NASDelay": -1}, {"DepDelay": 5, "typo": 1}])
def test_predict_rejects_bad_input(payload):
    assert client.post("/predict", json=payload).status_code == 422


def test_status_routes():
    assert client.get("/health").json()["status"] == "ok"
    assert client.get("/model").json()["test_rows"] > 0
