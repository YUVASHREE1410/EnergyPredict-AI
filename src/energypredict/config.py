import os
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[2]
ARTIFACT_ROOT = Path(os.environ.get("ENERGYPREDICT_ARTIFACTS_DIR", ROOT))
if not ARTIFACT_ROOT.is_absolute():
    ARTIFACT_ROOT = ROOT / ARTIFACT_ROOT
ARTIFACT_ROOT = ARTIFACT_ROOT.resolve()
RAW_DATA = ROOT / "data" / "raw" / "household_power_consumption.txt"
HOURLY_DATA = ARTIFACT_ROOT / "data" / "processed" / "hourly_consumption.csv"
MODEL_DIR = ARTIFACT_ROOT / "models"
REPORT_DIR = ARTIFACT_ROOT / "reports"
METRICS_PATH = REPORT_DIR / "evaluation.json"
MODEL_PATH = MODEL_DIR / "selected_model.joblib"
FEATURES = [
    "lag_1", "lag_2", "lag_3", "lag_24", "lag_48", "lag_168",
    "rolling_mean_24", "rolling_mean_168",
    "hour_sin", "hour_cos", "weekday_sin", "weekday_cos",
    "month_sin", "month_cos",
]


def get_cors_origins() -> list[str]:
    configured = os.environ.get("CORS_ORIGINS")
    if configured is None:
        if os.environ.get("APP_ENV", "development").lower() == "development":
            return ["http://localhost:5173", "http://127.0.0.1:5173"]
        return []

    origins = []
    for raw_origin in configured.split(","):
        origin = raw_origin.strip().rstrip("/")
        if not origin:
            continue
        parsed = urlsplit(origin)
        if (
            origin == "*"
            or parsed.scheme not in {"http", "https"}
            or not parsed.netloc
            or parsed.path
            or parsed.query
            or parsed.fragment
            or parsed.username
            or parsed.password
        ):
            raise ValueError(f"Invalid CORS origin: {raw_origin.strip()!r}")
        if origin not in origins:
            origins.append(origin)
    return origins
