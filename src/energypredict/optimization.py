from __future__ import annotations

import numpy as np
from scipy.optimize import linprog


def schedule_appliances(appliances, tariffs, max_simultaneous_kw: float) -> dict:
    """Minimize tariff cost while assigning each appliance its requested run hours."""
    if len(tariffs) != 24 or not np.isfinite(tariffs).all() or min(tariffs) < 0:
        raise ValueError("Provide 24 finite, non-negative hourly tariff values.")
    if max_simultaneous_kw <= 0:
        raise ValueError("Maximum simultaneous load must be positive.")
    if not appliances:
        raise ValueError("At least one appliance is required.")

    names = [item["name"] for item in appliances]
    if len(set(names)) != len(names):
        raise ValueError("Appliance names must be unique.")
    variable_count = len(appliances) * 24
    costs, equality, capacity, bounds = [], [], [], []
    for appliance in appliances:
        power_kw = appliance["power_w"] / 1000.0
        allowed = set(appliance["allowed_hours"])
        if appliance["duration_hours"] > len(allowed):
            raise ValueError(
                f"{appliance['name']} requires more run hours than its allowed time slots."
            )
        cost_row = []
        for hour in range(24):
            cost_row.append(power_kw * float(tariffs[hour]))
            bounds.append((0.0, 1.0) if hour in allowed else (0.0, 0.0))
        costs.extend(cost_row)
        row = [0.0] * variable_count
        offset = len(equality)
        for hour in range(24):
            row[offset * 24 + hour] = 1.0
        equality.append((row, appliance["duration_hours"]))

    equality_matrix = np.asarray([row for row, _ in equality], dtype=float)
    equality_values = np.asarray([value for _, value in equality], dtype=float)
    for hour in range(24):
        row = [0.0] * variable_count
        for appliance_index, appliance in enumerate(appliances):
            row[appliance_index * 24 + hour] = appliance["power_w"] / 1000.0
        capacity.append(row)
    constraints = {
        "A_ub": np.asarray(capacity),
        "b_ub": np.full(24, max_simultaneous_kw),
        "A_eq": equality_matrix,
        "b_eq": equality_values,
        "bounds": bounds,
        "method": "highs",
    }
    result = linprog(
        c=np.asarray(costs),
        **constraints,
    )
    if not result.success:
        raise ValueError(f"No feasible appliance schedule: {result.message}")
    baseline_objective = -np.asarray(costs)
    baseline = linprog(c=baseline_objective, **constraints)
    if not baseline.success:
        raise ValueError(f"Unable to calculate a feasible comparison schedule: {baseline.message}")

    schedules, optimized_cost, energy_kwh = [], 0.0, 0.0
    for index, appliance in enumerate(appliances):
        power_kw = appliance["power_w"] / 1000.0
        allocation = result.x[index * 24:(index + 1) * 24]
        slots = [
            {"hour": hour, "allocated_hours": round(float(value), 3),
             "tariff_inr_per_kwh": float(tariffs[hour])}
            for hour, value in enumerate(allocation) if value > 1e-4
        ]
        optimized_cost += power_kw * float(np.dot(allocation, tariffs))
        energy_kwh += power_kw * appliance["duration_hours"]
        schedules.append({
            "name": appliance["name"],
            "power_w": appliance["power_w"],
            "energy_kwh": round(power_kw * appliance["duration_hours"], 4),
            "optimized_slots": slots,
        })

    baseline_cost = float(np.dot(baseline.x, costs))
    return {
        "schedule": schedules,
        "total_energy_kwh": round(energy_kwh, 4),
        "baseline_cost_inr": round(baseline_cost, 2),
        "optimized_cost_inr": round(optimized_cost, 2),
        "estimated_cost_savings_inr": round(max(0.0, baseline_cost - optimized_cost), 2),
        "energy_savings_kwh": 0.0,
        "baseline_policy": (
            "Assumed high-tariff reference allocation under the same load limit; "
            "not a measured household schedule."
        ),
        "interpretation": (
            "This schedule shifts the same requested appliance run time. It can reduce "
            "electricity cost under the supplied time-varying tariffs; it does not claim "
            "an energy reduction."
        ),
    }
