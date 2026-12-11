from __future__ import annotations

import numpy as np
import pandas as pd


def analyze(hourly: pd.Series) -> dict:
    values = hourly.to_numpy(dtype=float)
    recent = hourly.tail(24 * 30)
    lag_correlation = float(hourly.corr(hourly.shift(24)))
    design = pd.DataFrame(
        {"previous_hour": hourly.shift(1), "previous_day": hourly.shift(24)}
    ).loc[recent.index].dropna()
    matrix = np.column_stack([np.ones(len(design)), design.to_numpy()])
    target = hourly.loc[design.index].to_numpy()
    gram = matrix.T @ matrix
    coefficients, _, rank, _ = np.linalg.lstsq(matrix, target, rcond=None)
    predicted = matrix @ coefficients
    mse = float(np.mean((target - predicted) ** 2))
    residual_gradient = (2.0 / len(target)) * matrix.T @ (predicted - target)
    daily = hourly.resample("D").sum()
    return {
        "statistics": {
            "mean_kwh": float(np.mean(values)),
            "median_kwh": float(np.median(values)),
            "variance_kwh_squared": float(np.var(values, ddof=1)),
            "standard_deviation_kwh": float(np.std(values, ddof=1)),
            "minimum_kwh": float(np.min(values)),
            "maximum_kwh": float(np.max(values)),
        },
        "correlation": {
            "method": "Pearson",
            "consumption_vs_previous_day": lag_correlation,
            "interpretation": "Correlation of hourly consumption with the same hour 24 hours earlier.",
        },
        "linear_algebra": {
            "design_matrix_shape": [int(v) for v in matrix.shape],
            "gram_matrix_shape": [int(v) for v in gram.shape],
            "gram_matrix": gram.tolist(),
            "rank": int(rank),
            "least_squares_coefficients": coefficients.tolist(),
        },
        "regression": {
            "method": "Multiple linear regression solved with NumPy least squares",
            "mse": mse,
            "residual_gradient_at_solution": residual_gradient.tolist(),
            "loss": "MSE = (1/n) * sum((y - y_hat)^2)",
            "gradient": "d(MSE)/d(beta) = (2/n) * X^T(X beta - y)",
            "gradient_descent_update": "beta := beta - learning_rate * gradient",
        },
        "time_series": {
            "window_hours": 24,
            "daily_moving_average_kwh": [
                {"date": timestamp.date().isoformat(), "value": float(value)}
                for timestamp, value in daily.rolling(7, min_periods=1).mean().tail(30).items()
            ],
        },
    }
