from __future__ import annotations

import json
from contextlib import asynccontextmanager
from datetime import timedelta
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field, field_validator, model_validator

from energypredict.config import FEATURES, METRICS_PATH, MODEL_PATH
from energypredict.data import load_hourly_dataset, recursive_features
from energypredict.math_analysis import analyze
from energypredict.optimization import schedule_appliances


@asynccontextmanager
async def lifespan(app: FastAPI):
    app.state.hourly = None
    app.state.model = None
    app.state.model_name = None
    app.state.metrics = None
    if MODEL_PATH.exists() and METRICS_PATH.exists():
        try:
            app.state.hourly = load_hourly_dataset()
            app.state.model = joblib.load(MODEL_PATH)
            app.state.metrics = json.loads(METRICS_PATH.read_text(encoding="utf-8"))
            app.state.model_name = app.state.metrics["selected_model"]
        except (OSError, ValueError, KeyError, json.JSONDecodeError) as exc:
            raise RuntimeError(f"Unable to load trained forecasting artifacts: {exc}") from exc
    yield


app = FastAPI(
    title="EnergyPredict AI API",
    description="Hourly household electricity forecasting, analysis, and optimization.",
    version="1.0.0",
    lifespan=lifespan,
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=False,
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)


def _ready(require_model=False):
    if getattr(app.state, "hourly", None) is None:
        raise HTTPException(
            status_code=503,
            detail="Hourly data/model artifacts are unavailable. Run scripts\\train_models.ps1 first.",
        )
    if require_model and app.state.model is None and app.state.model_name != "Seasonal naive":
        raise HTTPException(status_code=503, detail="A trained forecast model is unavailable.")


class BillRequest(BaseModel):
    daily_consumption_kwh: float = Field(gt=0, le=100_000)
    billing_days: int = Field(default=30, gt=0, le=366)
    tariff_inr_per_kwh: float = Field(default=8.0, ge=0, le=1_000_000)
    fixed_charge_inr: float = Field(default=0, ge=0, le=10_000_000)


class WhatIfRequest(BaseModel):
    appliance_name: str = Field(min_length=1, max_length=80)
    power_w: float = Field(gt=0, le=1_000_000)
    hours_per_day: float = Field(gt=0, le=24)
    days: int = Field(default=30, gt=0, le=366)
    tariff_inr_per_kwh: float = Field(default=8.0, ge=0, le=1_000_000)
    baseline_daily_kwh: float | None = Field(default=None, gt=0, le=100_000)


class Appliance(BaseModel):
    name: str = Field(min_length=1, max_length=80)
    power_w: float = Field(gt=0, le=1_000_000)
    duration_hours: float = Field(gt=0, le=24)
    allowed_hours: list[int] = Field(default_factory=lambda: list(range(24)), min_length=1)

    @field_validator("allowed_hours")
    @classmethod
    def valid_hours(cls, values):
        if any(hour < 0 or hour > 23 for hour in values) or len(set(values)) != len(values):
            raise ValueError("Allowed hours must be unique integers from 0 to 23.")
        return values


class OptimizationRequest(BaseModel):
    appliances: list[Appliance] = Field(min_length=1, max_length=30)
    hourly_tariffs_inr_per_kwh: list[float] = Field(min_length=24, max_length=24)
    max_simultaneous_kw: float = Field(gt=0, le=100_000)

    @field_validator("hourly_tariffs_inr_per_kwh")
    @classmethod
    def valid_tariffs(cls, values):
        if any(not np.isfinite(value) or value < 0 for value in values):
            raise ValueError("Hourly tariffs must be finite and non-negative.")
        return values


@app.get("/api/health")
def health():
    return {
        "status": "ok",
        "dataset_loaded": getattr(app.state, "hourly", None) is not None,
        "model_loaded": getattr(app.state, "model", None) is not None
        or getattr(app.state, "model_name", None) == "Seasonal naive",
    }


@app.get("/api/historical")
def historical(limit: int = Query(default=720, ge=24, le=8760)):
    _ready()
    series = app.state.hourly.tail(limit)
    return {
        "source": "UCI Individual household electric power consumption",
        "reference_date": app.state.hourly.index[-1].isoformat(),
        "unit": "kWh per hour",
        "points": [
            {"timestamp": timestamp.isoformat(), "consumption_kwh": float(value)}
            for timestamp, value in series.items()
        ],
    }


@app.get("/api/forecast")
def forecast(horizon: int = Query(default=24, ge=1, le=24)):
    _ready(require_model=True)
    history = app.state.hourly.copy()
    forecasts = []
    for _ in range(horizon):
        timestamp = history.index[-1] + timedelta(hours=1)
        if app.state.model_name == "Seasonal naive":
            value = float(history.iloc[-24])
        else:
            row = recursive_features(history.tail(168), timestamp)
            value = float(np.asarray(app.state.model.predict(row[FEATURES]))[0])
        value = max(0.0, value)
        forecasts.append({"timestamp": timestamp.isoformat(), "consumption_kwh": value})
        history.loc[timestamp] = value
    return {
        "model": app.state.model_name,
        "reference_date": app.state.hourly.index[-1].isoformat(),
        "unit": "kWh per hour",
        "horizon_hours": horizon,
        "points": forecasts,
    }


@app.get("/api/math")
def math_analysis():
    _ready()
    return analyze(app.state.hourly)


@app.get("/api/models")
def model_comparison():
    _ready()
    return app.state.metrics


@app.post("/api/bill")
def estimate_bill(request: BillRequest):
    energy = request.daily_consumption_kwh * request.billing_days
    variable_cost = energy * request.tariff_inr_per_kwh
    return {
        "billing_period_days": request.billing_days,
        "estimated_energy_kwh": round(energy, 3),
        "tariff_inr_per_kwh": request.tariff_inr_per_kwh,
        "energy_charge_inr": round(variable_cost, 2),
        "fixed_charge_inr": request.fixed_charge_inr,
        "estimated_total_inr": round(variable_cost + request.fixed_charge_inr, 2),
        "note": "Estimate uses the supplied flat tariff and excludes taxes, slabs, and utility-specific fees.",
    }


@app.post("/api/what-if")
def appliance_what_if(request: WhatIfRequest):
    _ready()
    additional_daily = (request.power_w / 1000.0) * request.hours_per_day
    baseline = request.baseline_daily_kwh or float(
        app.state.hourly.tail(24 * 30).resample("D").sum().mean()
    )
    additional_period = additional_daily * request.days
    return {
        "appliance_name": request.appliance_name,
        "formula": "E (kWh) = P (W) / 1000 * t (hours)",
        "additional_energy_kwh_per_day": round(additional_daily, 4),
        "additional_energy_kwh_for_period": round(additional_period, 4),
        "estimated_added_cost_inr": round(additional_period * request.tariff_inr_per_kwh, 2),
        "baseline_daily_kwh": round(baseline, 4),
        "projected_daily_kwh": round(baseline + additional_daily, 4),
        "increase_percent_of_baseline": round(100 * additional_daily / baseline, 2),
        "assumption": "Baseline defaults to the measured average daily energy over the dataset's latest 30 days.",
    }


@app.post("/api/optimization")
def optimize(request: OptimizationRequest):
    try:
        return schedule_appliances(
            [appliance.model_dump() for appliance in request.appliances],
            request.hourly_tariffs_inr_per_kwh,
            request.max_simultaneous_kw,
        )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@app.get("/api/recommendations")
def recommendations(tariff_inr_per_kwh: float = Query(default=8.0, gt=0, le=1_000_000)):
    _ready()
    recent = app.state.hourly.tail(24 * 30)
    profile = recent.groupby(recent.index.hour).mean()
    peak_hour = int(profile.idxmax())
    peak_value = float(profile.max())
    overall = float(profile.mean())
    daily = float(recent.resample("D").sum().mean())
    peak_premium = max(0.0, peak_value - overall)
    return {
        "historical_window_hours": int(len(recent)),
        "average_daily_kwh": round(daily, 3),
        "highest_average_hour": peak_hour,
        "highest_hour_average_kwh": round(peak_value, 4),
        "recommendations": [
            {
                "category": "cost optimization",
                "message": f"Consider shifting flexible loads away from hour {peak_hour:02d}:00, the highest average consumption hour in the latest 30 days.",
                "basis": "Observed historical hourly profile; shifting alone does not reduce kWh.",
            },
            {
                "category": "energy efficiency",
                "message": "Compare appliance standby and operating patterns against measured daily consumption before setting a savings target.",
                "basis": "A verified energy reduction requires lower appliance energy use, not merely a different schedule.",
            },
        ],
        "illustrative_peak_excess_cost_inr_per_hour": round(peak_premium * tariff_inr_per_kwh, 2),
        "cost_note": "Illustrative flat-tariff valuation only; no time-varying tariff was inferred from the historical dataset.",
    }
