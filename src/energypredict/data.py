from __future__ import annotations

import numpy as np
import pandas as pd

from energypredict.config import FEATURES, HOURLY_DATA, RAW_DATA


def build_hourly_dataset(raw_path=RAW_DATA, output_path=HOURLY_DATA) -> pd.Series:
    """Read the UCI minute-level file in chunks and aggregate kW readings to hourly kWh."""
    if not raw_path.exists():
        raise FileNotFoundError(
            f"UCI dataset not found at {raw_path}. Download the official archive first."
        )

    chunks = []
    for frame in pd.read_csv(
        raw_path,
        sep=";",
        usecols=["Date", "Time", "Global_active_power"],
        na_values=["?"],
        dtype={"Date": "string", "Time": "string", "Global_active_power": "float32"},
        chunksize=250_000,
        low_memory=False,
    ):
        timestamp = pd.to_datetime(
            frame["Date"].str.cat(frame["Time"], sep=" "),
            format="%d/%m/%Y %H:%M:%S",
            errors="coerce",
        )
        chunks.append(pd.Series(frame["Global_active_power"].to_numpy(), index=timestamp))

    minute_power = pd.concat(chunks).loc[lambda values: values.index.notna()]
    minute_power = minute_power[~minute_power.index.duplicated(keep="last")].sort_index()
    full_minutes = pd.date_range(minute_power.index.min(), minute_power.index.max(), freq="min")
    minute_power = minute_power.reindex(full_minutes)
    first_observation = minute_power.first_valid_index()
    if first_observation is None:
        raise ValueError("The UCI active-power column contains no valid observations.")
    minute_power = minute_power.loc[first_observation:].ffill()
    hourly_kwh = minute_power.resample("h").sum(min_count=1).div(60.0).rename("consumption_kwh")
    if hourly_kwh.isna().any() or not np.isfinite(hourly_kwh.to_numpy()).all():
        raise ValueError("Hourly aggregation produced missing or non-finite consumption values.")

    output_path.parent.mkdir(parents=True, exist_ok=True)
    hourly_kwh.rename_axis("timestamp").to_frame().to_csv(output_path, float_format="%.8f")
    return hourly_kwh


def load_hourly_dataset(path=HOURLY_DATA) -> pd.Series:
    frame = pd.read_csv(path, parse_dates=["timestamp"], index_col="timestamp")
    if "consumption_kwh" not in frame or frame.empty:
        raise ValueError(f"Hourly dataset is empty or malformed: {path}")
    values = frame["consumption_kwh"].astype(float).sort_index()
    values.name = "consumption_kwh"
    return values


def feature_frame(series: pd.Series) -> tuple[pd.DataFrame, pd.Series]:
    frame = pd.DataFrame(index=series.index)
    for lag in (1, 2, 3, 24, 48, 168):
        frame[f"lag_{lag}"] = series.shift(lag)
    shifted = series.shift(1)
    frame["rolling_mean_24"] = shifted.rolling(24, min_periods=24).mean()
    frame["rolling_mean_168"] = shifted.rolling(168, min_periods=168).mean()

    hour = series.index.hour.to_numpy()
    weekday = series.index.day_of_week.to_numpy()
    month = series.index.month.to_numpy() - 1
    frame["hour_sin"], frame["hour_cos"] = np.sin(2 * np.pi * hour / 24), np.cos(2 * np.pi * hour / 24)
    frame["weekday_sin"], frame["weekday_cos"] = (
        np.sin(2 * np.pi * weekday / 7), np.cos(2 * np.pi * weekday / 7)
    )
    frame["month_sin"], frame["month_cos"] = (
        np.sin(2 * np.pi * month / 12), np.cos(2 * np.pi * month / 12)
    )
    usable = frame[FEATURES].notna().all(axis=1)
    return frame.loc[usable, FEATURES], series.loc[usable]


def recursive_features(history: pd.Series, timestamp: pd.Timestamp) -> pd.DataFrame:
    """Create one feature row from observed history and earlier predictions only."""
    if len(history) < 168:
        raise ValueError("At least 168 hours of history are required for forecasting.")
    if history.index[-1] + pd.Timedelta(hours=1) != timestamp:
        raise ValueError("Forecast timestamp must immediately follow the supplied history.")
    row = {f"lag_{lag}": float(history.iloc[-lag]) for lag in (1, 2, 3, 24, 48, 168)}
    row["rolling_mean_24"] = float(history.iloc[-24:].mean())
    row["rolling_mean_168"] = float(history.iloc[-168:].mean())
    hour, weekday, month = timestamp.hour, timestamp.day_of_week, timestamp.month - 1
    row.update(
        hour_sin=np.sin(2 * np.pi * hour / 24),
        hour_cos=np.cos(2 * np.pi * hour / 24),
        weekday_sin=np.sin(2 * np.pi * weekday / 7),
        weekday_cos=np.cos(2 * np.pi * weekday / 7),
        month_sin=np.sin(2 * np.pi * month / 12),
        month_cos=np.cos(2 * np.pi * month / 12),
    )
    return pd.DataFrame([row], index=[timestamp], columns=FEATURES)
