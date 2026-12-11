from pathlib import Path
import os
import tempfile
import numpy as np
import pandas as pd
import unittest
from unittest.mock import patch

from energypredict.config import get_cors_origins
from energypredict.data import build_hourly_dataset, feature_frame, recursive_features
from energypredict.math_analysis import analyze
from energypredict.models import GradientDescentRegressor
from energypredict.optimization import schedule_appliances


class CoreTests(unittest.TestCase):
    def test_cors_is_explicit_in_production_and_local_only_in_development(self):
        with patch.dict(os.environ, {"APP_ENV": "production"}, clear=True):
            self.assertEqual(get_cors_origins(), [])

        with patch.dict(os.environ, {"CORS_ORIGINS": "https://dashboard.example, https://dashboard.example/"}):
            self.assertEqual(get_cors_origins(), ["https://dashboard.example"])

        with patch.dict(os.environ, {"CORS_ORIGINS": "*"}):
            with self.assertRaises(ValueError):
                get_cors_origins()

    def test_minute_imputation_uses_previous_observation_only(self):
        with tempfile.TemporaryDirectory() as directory:
            raw_path = Path(directory) / "minute_power.txt"
            output_path = Path(directory) / "hourly.csv"
            rows = ["Date;Time;Global_active_power"]
            for minute in range(60):
                reading = "?" if minute == 10 else "9.0" if minute == 11 else "1.0"
                rows.append(f"01/01/2020;00:{minute:02d}:00;{reading}")
            raw_path.write_text("\n".join(rows), encoding="utf-8")

            hourly = build_hourly_dataset(raw_path, output_path)

            self.assertEqual(len(hourly), 1)
            self.assertAlmostEqual(hourly.iloc[0], 68 / 60)

    def test_features_are_shifted_and_recursive_match_batch(self):
        index = pd.date_range("2020-01-01", periods=24 * 10, freq="h")
        series = pd.Series(np.arange(len(index), dtype=float), index=index)
        x, y = feature_frame(series)
        timestamp = x.index[0]
        row = recursive_features(series.loc[:timestamp - pd.Timedelta(hours=1)].tail(168), timestamp)
        pd.testing.assert_series_equal(x.loc[timestamp], row.loc[timestamp], check_names=False)
        self.assertEqual(y.loc[timestamp], series.loc[timestamp])
        self.assertEqual(x.loc[timestamp, "lag_1"], series.loc[timestamp - pd.Timedelta(hours=1)])

    def test_custom_regression_learns_linear_relation(self):
        x = np.arange(60, dtype=float).reshape(-1, 1)
        y = 2.5 * x[:, 0] + 4
        model = GradientDescentRegressor(iterations=700).fit(x, y)
        self.assertLess(np.mean((model.predict(x) - y) ** 2), 1e-3)

    def test_math_analysis_matches_numpy_formulas(self):
        index = pd.date_range("2020-01-01", periods=24 * 45, freq="h")
        values = 0.5 + np.sin(np.arange(len(index)) / 17) + np.arange(len(index)) / 10000
        series = pd.Series(values, index=index)
        result = analyze(series)

        self.assertAlmostEqual(result["statistics"]["mean_kwh"], np.mean(values), places=12)
        self.assertAlmostEqual(result["statistics"]["median_kwh"], np.median(values), places=12)
        self.assertAlmostEqual(
            result["statistics"]["variance_kwh_squared"], np.var(values, ddof=1), places=12
        )
        self.assertAlmostEqual(
            result["statistics"]["standard_deviation_kwh"], np.std(values, ddof=1), places=12
        )
        self.assertAlmostEqual(
            result["correlation"]["consumption_vs_previous_day"],
            np.corrcoef(values[24:], values[:-24])[0, 1],
            places=12,
        )
        self.assertEqual(result["linear_algebra"]["design_matrix_shape"], [720, 3])
        self.assertLess(result["regression"]["mse"], 1.0)
        self.assertLess(np.max(np.abs(result["regression"]["residual_gradient_at_solution"])), 1e-8)

    def test_linear_programming_schedule_respects_tariffs_and_energy(self):
        tariffs = [2.0] * 24
        tariffs[0] = 20.0
        result = schedule_appliances(
            [{"name": "washer", "power_w": 1000, "duration_hours": 1, "allowed_hours": list(range(24))}],
            tariffs,
            max_simultaneous_kw=2,
        )
        self.assertEqual(result["schedule"][0]["optimized_slots"][0]["hour"], 1)
        self.assertEqual(result["energy_savings_kwh"], 0)
        self.assertGreater(result["estimated_cost_savings_inr"], 0)

    def test_linear_programming_rejects_impossible_duration(self):
        with self.assertRaisesRegex(ValueError, "requires more run hours"):
            schedule_appliances(
                [{"name": "washer", "power_w": 1000, "duration_hours": 2, "allowed_hours": [1]}],
                [5.0] * 24,
                max_simultaneous_kw=2,
            )


if __name__ == "__main__":
    unittest.main()
