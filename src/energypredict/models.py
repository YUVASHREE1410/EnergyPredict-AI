from __future__ import annotations

import numpy as np
from sklearn.preprocessing import StandardScaler


class GradientDescentRegressor:
    """Multiple linear regression optimized by batch gradient descent."""

    def __init__(self, learning_rate: float = 0.03, iterations: int = 800):
        self.learning_rate = learning_rate
        self.iterations = iterations
        self.scaler = StandardScaler()

    def fit(self, x, y):
        x_scaled = self.scaler.fit_transform(np.asarray(x, dtype=float))
        target = np.asarray(y, dtype=float)
        self.target_mean_ = float(target.mean())
        self.target_scale_ = float(target.std()) or 1.0
        target_scaled = (target - self.target_mean_) / self.target_scale_
        design = np.column_stack((np.ones(len(x_scaled)), x_scaled))
        self.coef_ = np.zeros(design.shape[1], dtype=float)
        for _ in range(self.iterations):
            gradient = (2.0 / len(target_scaled)) * design.T @ (
                design @ self.coef_ - target_scaled
            )
            self.coef_ -= self.learning_rate * gradient
        return self

    def predict(self, x):
        x_scaled = self.scaler.transform(np.asarray(x, dtype=float))
        design = np.column_stack((np.ones(len(x_scaled)), x_scaled))
        return design @ self.coef_ * self.target_scale_ + self.target_mean_

    def coefficients(self):
        return self.coef_.copy()
