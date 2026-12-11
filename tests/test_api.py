import json
import unittest
import numpy as np
import pandas as pd

from fastapi.testclient import TestClient

from energypredict.api import app
from energypredict.config import METRICS_PATH, REPORT_DIR


class ApiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.client_context = TestClient(app)
        cls.client = cls.client_context.__enter__()

    @classmethod
    def tearDownClass(cls):
        cls.client_context.__exit__(None, None, None)

    def test_historical_forecast_math_and_model_endpoints(self):
        health = self.client.get("/api/health")
        self.assertEqual(health.status_code, 200)
        self.assertTrue(health.json()["dataset_loaded"])
        self.assertTrue(health.json()["model_loaded"])

        history = self.client.get("/api/historical", params={"limit": 24})
        self.assertEqual(history.status_code, 200)
        self.assertEqual(len(history.json()["points"]), 24)
        self.assertEqual(history.json()["unit"], "kWh per hour")

        forecast = self.client.get("/api/forecast", params={"horizon": 24})
        self.assertEqual(forecast.status_code, 200)
        self.assertEqual(len(forecast.json()["points"]), 24)
        self.assertTrue(all(point["consumption_kwh"] >= 0 for point in forecast.json()["points"]))

        analysis = self.client.get("/api/math")
        self.assertEqual(analysis.status_code, 200)
        self.assertIn("standard_deviation_kwh", analysis.json()["statistics"])

        comparison = self.client.get("/api/models")
        self.assertEqual(comparison.status_code, 200)
        self.assertIn("XGBoost", comparison.json()["models"])
        self.assertIn("recursive_24h_test", comparison.json())

        recommendations = self.client.get("/api/recommendations")
        self.assertEqual(recommendations.status_code, 200)
        self.assertGreater(recommendations.json()["average_daily_kwh"], 0)

    def test_bill_what_if_and_linear_programming_endpoints(self):
        bill = self.client.post("/api/bill", json={
            "daily_consumption_kwh": 10, "billing_days": 30,
            "tariff_inr_per_kwh": 8, "fixed_charge_inr": 50,
        })
        self.assertEqual(bill.status_code, 200)
        self.assertEqual(bill.json()["estimated_total_inr"], 2450)

        impact = self.client.post("/api/what-if", json={
            "appliance_name": "Test load", "power_w": 1000, "hours_per_day": 2,
            "days": 30, "tariff_inr_per_kwh": 8,
        })
        self.assertEqual(impact.status_code, 200)
        self.assertEqual(impact.json()["additional_energy_kwh_for_period"], 60)
        self.assertEqual(impact.json()["estimated_added_cost_inr"], 480)

        tariffs = [20.0] + [2.0] * 23
        schedule = self.client.post("/api/optimization", json={
            "appliances": [{
                "name": "Washer", "power_w": 1000, "duration_hours": 1,
                "allowed_hours": list(range(24)),
            }],
            "hourly_tariffs_inr_per_kwh": tariffs,
            "max_simultaneous_kw": 2,
        })
        self.assertEqual(schedule.status_code, 200)
        self.assertEqual(schedule.json()["schedule"][0]["optimized_slots"][0]["hour"], 1)
        self.assertEqual(schedule.json()["energy_savings_kwh"], 0)
        self.assertGreater(schedule.json()["estimated_cost_savings_inr"], 0)

    def test_input_validation_and_infeasible_schedule(self):
        invalid_bill = self.client.post("/api/bill", json={"daily_consumption_kwh": -1})
        self.assertEqual(invalid_bill.status_code, 422)

        infeasible = self.client.post("/api/optimization", json={
            "appliances": [{
                "name": "High load", "power_w": 5000, "duration_hours": 1,
                "allowed_hours": [0],
            }],
            "hourly_tariffs_inr_per_kwh": [5] * 24,
            "max_simultaneous_kw": 1,
        })
        self.assertEqual(infeasible.status_code, 422)

    def test_saved_one_step_metrics_match_test_predictions(self):
        report = pd.read_csv(REPORT_DIR / "test_predictions.csv")
        actual = report["actual_kwh"].to_numpy()
        predicted = report["predicted_kwh"].to_numpy()
        errors = actual - predicted
        mse = float(np.mean(errors ** 2))
        expected = {
            "mae": float(np.mean(np.abs(errors))),
            "mse": mse,
            "rmse": float(np.sqrt(mse)),
            "r2": float(1 - np.sum(errors ** 2) / np.sum((actual - actual.mean()) ** 2)),
        }
        saved = json.loads(METRICS_PATH.read_text(encoding="utf-8"))["selected_test"]
        for metric, value in expected.items():
            self.assertAlmostEqual(saved[metric], value, delta=1e-8)


if __name__ == "__main__":
    unittest.main()
