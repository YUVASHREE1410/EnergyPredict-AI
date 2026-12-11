from __future__ import annotations

import json
import time
from datetime import datetime, timezone

import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from xgboost import XGBRegressor

from energypredict.config import FEATURES, METRICS_PATH, MODEL_DIR, MODEL_PATH, REPORT_DIR
from energypredict.data import build_hourly_dataset, feature_frame, load_hourly_dataset
from energypredict.models import GradientDescentRegressor


def _scores(actual, predicted):
    return {
        "mae": float(mean_absolute_error(actual, predicted)),
        "mse": float(mean_squared_error(actual, predicted)),
        "rmse": float(np.sqrt(mean_squared_error(actual, predicted))),
        "r2": float(r2_score(actual, predicted)),
    }


def _predict(model, x):
    return np.maximum(0.0, np.asarray(model.predict(x), dtype=float))


def _recursive_24(model, name: str, history: pd.Series, start: pd.Timestamp):
    predictions = []
    running = history.copy()
    for step in range(24):
        timestamp = start + pd.Timedelta(hours=step)
        if name == "Seasonal naive":
            value = float(running.iloc[-24])
        else:
            from energypredict.data import recursive_features
            row = recursive_features(running, timestamp)
            value = float(_predict(model, row[FEATURES])[0])
        predictions.append(max(0.0, value))
        running.loc[timestamp] = predictions[-1]
    return predictions


def train_models(rebuild_data: bool = False):
    """Train candidates, select on validation only, then evaluate once on the test period."""
    started = time.perf_counter()
    MODEL_DIR.mkdir(parents=True, exist_ok=True)
    REPORT_DIR.mkdir(parents=True, exist_ok=True)
    hourly = build_hourly_dataset() if rebuild_data else load_hourly_dataset()
    x, y = feature_frame(hourly)
    count = len(x)
    train_end = int(count * 0.70)
    validation_end = int(count * 0.85)
    x_train, y_train = x.iloc[:train_end], y.iloc[:train_end]
    x_val, y_val = x.iloc[train_end:validation_end], y.iloc[train_end:validation_end]
    x_train_val, y_train_val = x.iloc[:validation_end], y.iloc[:validation_end]
    x_test, y_test = x.iloc[validation_end:], y.iloc[validation_end:]
    if min(len(x_train), len(x_val), len(x_test)) == 0:
        raise ValueError("Not enough hourly observations for chronological train/validation/test splits.")

    candidates = {
        "Custom linear regression": GradientDescentRegressor(learning_rate=0.03, iterations=800),
        "Random forest": RandomForestRegressor(
            n_estimators=120, max_depth=18, min_samples_leaf=2,
            n_jobs=-1, random_state=42,
        ),
        "XGBoost": XGBRegressor(
            n_estimators=260, max_depth=6, learning_rate=0.04,
            subsample=0.85, colsample_bytree=0.9, reg_lambda=1.0,
            objective="reg:squarederror", n_jobs=-1, random_state=42,
            verbosity=0,
        ),
    }
    fitted = {}
    validation = {}
    for name, model in candidates.items():
        model.fit(x_train, y_train)
        fitted[name] = model
        validation[name] = _scores(y_val, _predict(model, x_val))
    validation["Seasonal naive"] = _scores(y_val, np.maximum(0.0, x_val["lag_24"].to_numpy()))
    selected_name = min(validation, key=lambda key: validation[key]["rmse"])

    final_models = {}
    for name, model in candidates.items():
        model.fit(x_train_val, y_train_val)
        final_models[name] = model
        joblib.dump(model, MODEL_DIR / f"{_slug(name)}.joblib")
    selected_model = final_models.get(selected_name)
    test_prediction = (
        np.maximum(0.0, x_test["lag_24"].to_numpy())
        if selected_name == "Seasonal naive"
        else _predict(selected_model, x_test)
    )
    test_metrics = _scores(y_test, test_prediction)
    test_output = pd.DataFrame(
        {"actual_kwh": y_test, "predicted_kwh": test_prediction}, index=y_test.index
    )
    test_output.index.name = "timestamp"
    test_output.to_csv(REPORT_DIR / "test_predictions.csv", float_format="%.8f")

    # Each origin only sees measurements available before it; all 24 future targets are recursive.
    recursive_actual, recursive_prediction = [], []
    origins = range(0, max(0, len(x_test) - 23), 24)
    for offset in origins:
        origin = x_test.index[offset]
        history = hourly.loc[hourly.index < origin].tail(168)
        actual_block = hourly.loc[origin:origin + pd.Timedelta(hours=23)]
        if len(history) == 168 and len(actual_block) == 24:
            recursive_prediction.extend(_recursive_24(selected_model, selected_name, history, origin))
            recursive_actual.extend(actual_block.to_list())
    recursive_metrics = _scores(recursive_actual, recursive_prediction) if recursive_actual else None

    comparison = {
        name: {
            "validation": validation[name],
            "test": (
                _scores(
                    y_test,
                    np.maximum(0.0, x_test["lag_24"].to_numpy())
                    if name == "Seasonal naive" else _predict(final_models[name], x_test),
                )
            ),
        }
        for name in validation
    }
    if selected_model is not None:
        joblib.dump(selected_model, MODEL_PATH)
    payload = {
        "selected_model": selected_name,
        "models": comparison,
        "selected_test": test_metrics,
        "recursive_24h_test": recursive_metrics,
        "data": {
            "source": "UCI Individual household electric power consumption",
            "hourly_observations": int(len(hourly)),
            "feature_rows": int(count),
            "train_rows": int(len(x_train)),
            "validation_rows": int(len(x_val)),
            "test_rows": int(len(x_test)),
            "first_hour": hourly.index.min().isoformat(),
            "last_hour": hourly.index.max().isoformat(),
            "train_end": x_train.index[-1].isoformat(),
            "validation_end": x_val.index[-1].isoformat(),
            "test_start": x_test.index[0].isoformat(),
            "test_end": x_test.index[-1].isoformat(),
            "recursive_24h_blocks": int(len(recursive_actual) // 24),
            "feature_names": FEATURES,
        },
        "trained_at_utc": datetime.now(timezone.utc).isoformat(),
        "training_seconds": round(time.perf_counter() - started, 2),
    }
    METRICS_PATH.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    return payload


def _slug(name):
    return name.lower().replace(" ", "_").replace("-", "_")
