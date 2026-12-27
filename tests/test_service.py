import io
import json
from datetime import date

import httpx
import numpy as np
import pandas as pd
import pytest
from fastapi.testclient import TestClient

from service import data, train
from service.app import MODEL, app
from service.train import check_error, fit

client = TestClient(app)


@pytest.fixture(autouse=True)
def no_key(monkeypatch):
    monkeypatch.delenv("API_KEY", raising=False)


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


@pytest.mark.parametrize("number", ["NaN", "Infinity", "1e400"])
def test_numbers_that_json_cannot_hold_are_rejected(number):
    response = client.post("/predict", content='{"DepDelay": %s}' % number,
                           headers={"content-type": "application/json"})
    assert response.status_code == 422
    assert response.json()["detail"][0]["loc"] == ["body", "DepDelay"]


@pytest.mark.parametrize("kind, content", [
    ("application/json", rb'{"DepDelay": "\ud800"}'), ("application/json", rb'{"DepDelay": 5, "\ud800": 1}'),
    ("text/plain", b"\xff")], ids=["half character", "half character in a name", "not text"])
def test_input_that_cannot_be_repeated_is_rejected(kind, content):
    response = client.post("/predict", content=content, headers={"content-type": kind})
    assert response.status_code == 422 and response.json()["detail"][0]["msg"]


def test_open_paths_stay_open_behind_a_path_prefix(monkeypatch):
    monkeypatch.setenv("API_KEY", "secret")
    prefixed = TestClient(app, root_path="/api")
    for path in ("/api/health", "/api/docs", "/api/openapi.json"):
        assert prefixed.get(path).status_code == 200
    for path in ("/api/model", "/model", "/api/health/model", "/apihealth", "/api/api/health"):
        assert prefixed.get(path).status_code == 401


def test_a_key_is_required_everywhere_but_health_and_docs(monkeypatch):
    monkeypatch.setenv("API_KEY", "clé")
    routes = [("GET", "/model", None), ("POST", "/predict", {"DepDelay": 30}),
              ("POST", "/predict/takeoff", {"DepDelay": 40, "TaxiOut": 15, "CRSElapsedTime": 90,
                                            "Distance": 370})]
    for method, path, body in routes:
        for headers in ({}, {"X-API-Key": "wrong"}, {"X-API-Key": ""}):
            response = client.request(method, path, json=body, headers=headers)
            assert response.status_code == 401 and "X-API-Key" in response.json()["detail"]
        right = {"X-API-Key": "clé".encode()}
        assert client.request(method, path, json=body, headers=right).status_code == 200
    # The key comes first, whatever else is wrong with the request.
    assert client.post("/predict", content="{bad").status_code == 401
    assert client.get("/no-such-route").status_code == 401
    assert client.get("/model", headers={"Host": "x/health?"}).status_code == 401
    for path in ("/health", "/docs", "/redoc", "/openapi.json"):
        assert client.get(path).status_code == 200


@pytest.mark.parametrize("key, warnings", [(None, 1), ("", 1), ("secret", 0)])
def test_an_open_api_logs_one_warning_at_startup(monkeypatch, caplog, key, warnings):
    monkeypatch.delenv("API_KEY", raising=False)
    if key is not None:
        monkeypatch.setenv("API_KEY", key)
    with TestClient(app) as started:
        assert started.get("/model").status_code == (401 if key else 200)
    assert [record.levelname for record in caplog.records if "API_KEY" in record.message] == [
        "WARNING"] * warnings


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


def test_a_web_page_in_place_of_the_zip_is_not_cached(monkeypatch, tmp_path):
    page = httpx.MockTransport(lambda request: httpx.Response(200, text="<html>Maintenance</html>"))
    monkeypatch.setattr(httpx, "stream", httpx.Client(transport=page).stream)
    monkeypatch.setattr(data, "CACHE", tmp_path)
    with pytest.raises(RuntimeError, match="2026-10"):
        data.load_month(2026, 10)
    assert not list(tmp_path.iterdir())


def flights(rows, seed, noise=5):
    """Flights that arrive as late as they left, plus taxi time, less 15 minutes and 1 per 100 miles."""
    rng = np.random.default_rng(seed)
    frame = pd.DataFrame(0.0, index=range(rows), columns=data.FEATURES)
    frame["Origin"] = np.where(np.arange(rows) % 10, "PHX", "TUS")
    frame["DepDelay"] = rng.uniform(-10, 120, rows)
    frame["TaxiOut"] = rng.uniform(5, 40, rows)
    frame["Distance"] = rng.uniform(100, 3000, rows)
    frame["CRSElapsedTime"] = 40 + frame["Distance"] / 8
    frame["ArrDelay"] = (frame["DepDelay"] + frame["TaxiOut"] - 15 - frame["Distance"] / 100
                         + rng.normal(0, noise, rows))
    return frame


@pytest.fixture
def retrain(monkeypatch, tmp_path):
    """Runs the training command on made-up months. Returns the saved model, or None if unchanged."""
    path = tmp_path / "model.json"
    monkeypatch.setattr(train, "ARTIFACT", path)

    def run(newest, months=None, current=None, *options):
        months = months or {}
        monkeypatch.setattr(train, "latest_month", lambda: newest)
        monkeypatch.setattr(train, "load_month", lambda year, month: months.get(
            (year, month), flights(1000, year * 12 + month)))
        monkeypatch.setattr("sys.argv", ["train", "--months", "3", *options])
        before = json.dumps(current)
        path.write_text(before)
        train.main()
        after = path.read_text()
        return None if after == before else json.loads(after)
    return run


@pytest.fixture
def current(retrain):
    return retrain((2026, 9), None, {"test_period": "2026-08"}, "--force")


def test_retraining_saves_a_model_tested_on_the_newest_month(retrain, current):
    saved = retrain((2026, 10), None, current)
    assert saved["test_period"] == "2026-10" and saved["train_period"] == ["2026-07", "2026-09"]
    metrics = saved["takeoff"]["metrics"]
    assert metrics["mae_minutes"] < metrics["mae_minutes_simple_rule"]


@pytest.mark.parametrize("newest", [(2026, 9), (2026, 8)])
def test_retraining_needs_a_newer_month(retrain, current, newest):
    assert retrain(newest, None, current) is None


@pytest.mark.parametrize("month", [(2026, 10), (2026, 8)])
@pytest.mark.parametrize("partial", [
    flights(300, 0), flights(1000, 0).assign(Origin="PHX")], ids=["few flights", "no Tucson"])
def test_an_incomplete_month_is_refused(retrain, current, month, partial):
    with pytest.raises(SystemExit, match="looks incomplete"):
        retrain((2026, 10), {month: partial}, current)


def test_a_model_worse_than_the_current_one_is_refused(retrain, current):
    shifted = flights(1000, 0)
    shifted["ArrDelay"] += 4
    with pytest.raises(SystemExit, match="on the same flights"):
        retrain((2026, 10), {(2026, month): shifted for month in (7, 8, 9)}, current)


def test_a_takeoff_model_may_not_be_clearly_worse_than_the_simple_rule():
    test = flights(200, 0)

    def check(error):
        takeoff = {"intercept": 0, "coefficients": {"DepDelay": 1},
                   "metrics": {"mae_minutes": error, "mae_minutes_simple_rule": 7.76}}
        train.check_same_flights(takeoff | {"takeoff": takeoff}, takeoff | {"takeoff": takeoff}, test)
    check(7.92)  # December 2022, trained on the 12 months before it
    with pytest.raises(SystemExit, match="simple rule"):
        check(9)
