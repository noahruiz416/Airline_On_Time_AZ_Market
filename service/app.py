"""Arrival delay API: uvicorn service.app:app

Set API_KEY to require it in the X-API-Key header. Only /health and the docs stay open.
"""
import hmac
import json
import logging
import os
from contextlib import asynccontextmanager

from fastapi import FastAPI, Response, Security
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.security import APIKeyHeader
from pydantic import BaseModel, ConfigDict, Field

from .train import ARTIFACT

MODEL = json.loads(ARTIFACT.read_text())


@asynccontextmanager
async def lifespan(app):
    if not os.environ.get("API_KEY"):
        logging.getLogger("uvicorn.error").warning("API_KEY is not set, so the API is open to anyone")
    yield


app = FastAPI(title="Arizona airline arrival delay", lifespan=lifespan)
OPEN_PATHS = {"/health", app.docs_url, app.redoc_url, app.openapi_url}
# Only adds the Authorize button to the docs. require_key does the checking.
documented_key = [Security(APIKeyHeader(name="X-API-Key", auto_error=False))]


@app.middleware("http")
async def require_key(request, call_next):
    """Runs before routing and parsing, so a new route is closed unless listed above."""
    expected = os.environ.get("API_KEY")
    # Headers arrive as latin-1 text. Bytes let compare_digest accept any character.
    sent = request.headers.get("X-API-Key", "").encode("latin-1")
    # Not request.url.path, which is built from the Host header the caller sends.
    # Behind a proxy, uvicorn --root-path puts the prefix in front of the path.
    path = request.scope["path"].removeprefix(request.scope.get("root_path", ""))
    if expected and path not in OPEN_PATHS and not hmac.compare_digest(sent, expected.encode()):
        return JSONResponse({"detail": "Missing or wrong X-API-Key header"}, status_code=401)
    return await call_next(request)


@app.exception_handler(RequestValidationError)
def invalid_request(request, error):
    # Leave out the input, which can hold NaN or bytes that a JSON answer cannot repeat.
    detail = [{key: item[key] for key in ("type", "loc", "msg")} for item in error.errors()]
    # json.dumps escapes half characters in field names. JSONResponse fails on them.
    return Response(json.dumps({"detail": detail}), 422, media_type="application/json")


class Flight(BaseModel):
    """Minutes, as BTS reports them. Leave a cause at 0 when it does not apply."""
    model_config = ConfigDict(extra="forbid")

    DepDelay: float = Field(ge=-1440, le=5000, description="Negative when it left early")
    CarrierDelay: float = Field(0, ge=0, le=5000)
    SecurityDelay: float = Field(0, ge=0, le=5000)
    WeatherDelay: float = Field(0, ge=0, le=5000)
    NASDelay: float = Field(0, ge=0, le=5000)
    LateAircraftDelay: float = Field(0, ge=0, le=5000)


class Departure(BaseModel):
    """What is known once a flight is in the air."""
    model_config = ConfigDict(extra="forbid")

    DepDelay: float = Field(ge=-1440, le=5000, description="Minutes. Negative when it left early")
    TaxiOut: float = Field(ge=0, le=600, description="Minutes from gate to takeoff")
    CRSElapsedTime: float = Field(gt=0, le=1000, description=(
        "Scheduled gate to gate minutes, not the difference between two local times"))
    Distance: float = Field(gt=0, le=6000, description="Miles")


def regression(model, inputs):
    return model["intercept"] + sum(
        weight * getattr(inputs, name) for name, weight in model["coefficients"].items())


@app.get("/health")
def health():
    return {"status": "ok", "trained_at": MODEL["trained_at"]}


@app.get("/model", dependencies=documented_key)
def model():
    return MODEL


@app.post("/predict", dependencies=documented_key)
def predict(flight: Flight):
    """The original model, for flights that arrived late. It covers no others.

    BTS assigns the causes after landing, so this cannot forecast.
    """
    return {"predicted_arrival_delay_minutes": round(regression(MODEL, flight), 1)}


@app.post("/predict/takeoff", dependencies=documented_key)
def predict_takeoff(departure: Departure):
    """Forecast a domestic flight that has just left Phoenix or Tucson. Negative means early."""
    minutes = round(regression(MODEL["takeoff"], departure), 1)
    return {"predicted_arrival_delay_minutes": minutes,
            "at_least_15_minutes_late": minutes >= 15}
