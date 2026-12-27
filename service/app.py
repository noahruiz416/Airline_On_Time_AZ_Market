"""Arrival delay API: uvicorn service.app:app"""
import json

from fastapi import FastAPI
from pydantic import BaseModel, ConfigDict, Field

from .train import ARTIFACT

MODEL = json.loads(ARTIFACT.read_text())
app = FastAPI(title="Arizona airline arrival delay")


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
    CRSElapsedTime: float = Field(gt=0, le=1000, description="Scheduled gate to gate minutes")
    Distance: float = Field(gt=0, le=6000, description="Miles")


def regression(model, inputs):
    return model["intercept"] + sum(
        weight * getattr(inputs, name) for name, weight in model["coefficients"].items())


@app.get("/health")
def health():
    return {"status": "ok", "trained_at": MODEL["trained_at"]}


@app.get("/model")
def model():
    return MODEL


@app.post("/predict")
def predict(flight: Flight):
    """The original model. BTS assigns the causes after landing, so this cannot forecast."""
    return {"predicted_arrival_delay_minutes": round(regression(MODEL, flight), 1)}


@app.post("/predict/takeoff")
def predict_takeoff(departure: Departure):
    """Forecast a flight that has just taken off. Negative means early."""
    minutes = regression(MODEL["takeoff"], departure)
    return {"predicted_arrival_delay_minutes": round(minutes, 1),
            "at_least_15_minutes_late": minutes >= 15}
