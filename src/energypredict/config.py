from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RAW_DATA = ROOT / "data" / "raw" / "household_power_consumption.txt"
HOURLY_DATA = ROOT / "data" / "processed" / "hourly_consumption.csv"
MODEL_DIR = ROOT / "models"
REPORT_DIR = ROOT / "reports"
METRICS_PATH = REPORT_DIR / "evaluation.json"
MODEL_PATH = MODEL_DIR / "selected_model.joblib"
FEATURES = [
    "lag_1", "lag_2", "lag_3", "lag_24", "lag_48", "lag_168",
    "rolling_mean_24", "rolling_mean_168",
    "hour_sin", "hour_cos", "weekday_sin", "weekday_cos",
    "month_sin", "month_cos",
]
