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


@app.get("/health")
def health():
    return {"status": "ok", "trained_at": MODEL["trained_at"]}


@app.get("/model")
def model():
    return MODEL


@app.post("/predict")
def predict(flight: Flight):
    minutes = MODEL["intercept"] + sum(
        weight * getattr(flight, name) for name, weight in MODEL["coefficients"].items())
    return {"predicted_arrival_delay_minutes": round(minutes, 1)}
