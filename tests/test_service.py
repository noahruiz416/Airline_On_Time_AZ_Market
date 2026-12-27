import io
from datetime import date

import httpx
import numpy as np
import pandas as pd
import pytest
from fastapi.testclient import TestClient

from service import data
from service.app import MODEL, app
from service.train import check_error, fit

client = TestClient(app)


def test_flight_filters():
    csv = io.StringIO(
        "FlightDate,Origin,ArrDelay,DepDelay,TaxiOut,CRSElapsedTime,Distance,"
        "CarrierDelay,WeatherDelay,NASDelay,SecurityDelay,LateAircraftDelay\n"
        "2026-01-01,PHX,20,25,10,90,370,20,0,0,0,0\n"
        "2026-01-01,TUS,5,8,10,90,370,,,,,\n"
        "2026-01-01,PHX,-3,0,10,90,370,,,,,\n"
        "2026-01-01,PHX,,30,10,90,370,,,,,\n"
        "2026-01-01,LAX,40,40,10,90,370,40,0,0,0,0\n")
    flights = data.arizona_flights(csv)
    assert flights["ArrDelay"].tolist() == [20, 5, -3]
    late = data.arrived_late(flights)
    assert late["Origin"].tolist() == ["PHX", "TUS"]
    assert late["CarrierDelay"].tolist() == [20, 0]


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


def test_takeoff_forecast():
    flight = {"DepDelay": 40, "TaxiOut": 15, "CRSElapsedTime": 90, "Distance": 370}
    late = client.post("/predict/takeoff", json=flight).json()
    early = client.post("/predict/takeoff", json=flight | {"DepDelay": -5}).json()
    assert late["at_least_15_minutes_late"] and not early["at_least_15_minutes_late"]
    assert late["predicted_arrival_delay_minutes"] > early["predicted_arrival_delay_minutes"]
    assert client.post("/predict/takeoff", json={"DepDelay": 40}).status_code == 422


def test_a_much_worse_model_is_not_saved():
    def model(landed, takeoff):
        return {"metrics": {"mae_minutes": landed}, "takeoff": {"metrics": {"mae_minutes": takeoff}}}
    check_error(model(3, 7), model(3.5, 8))
    with pytest.raises(SystemExit, match="takeoff"):
        check_error(model(3, 7), model(3, 20))
