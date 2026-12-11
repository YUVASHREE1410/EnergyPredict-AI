# Interview Preparation — EnergyPredict AI

## Project summary

Built an end-to-end household electricity forecasting dashboard using the UCI Individual household electric power consumption dataset. Implemented minute-to-hour preprocessing, leakage-aware time-series features, chronological model selection, recursive forecasting, a FastAPI API, a React dashboard, and a linear-programming appliance scheduler. Report only the metrics actually written to `reports/evaluation.json`; the figures depend on the trained model artifacts in this workspace.

## Technical questions and answers

### Why is the split chronological?

Random splitting would let a model train on future consumption patterns and evaluate on earlier periods. A chronological train/validation/test split better reflects forecasting future demand. Validation is used for model selection; the final test remains untouched until evaluation.

### How is hourly energy computed?

The source active-power readings are in kW at approximately one-minute intervals. Summing a complete hour's readings and dividing by 60 converts kW-minutes to kWh. Missing values and absent minute timestamps are filled using the last observed reading; leading unknown readings are discarded. This avoids using future readings to impute the past.

### What prevents feature leakage?

Lagged features only use values before their target hour. Rolling means are calculated after shifting the target series by one hour. Recursive multi-step evaluation feeds predictions into subsequent forecast features rather than future actual targets.

### How is the 24-hour forecast generated?

The selected model predicts one hourly value. That prediction is appended to the available history, then features for the next hour are rebuilt from observed history and earlier predictions. This repeats for all 24 hours.

### What models are compared?

The project compares a NumPy batch-gradient-descent multiple linear regression, scikit-learn Random Forest, XGBoost regressor, and a seasonal-naive value from 24 hours earlier. The lowest validation RMSE selects the model. MAE, MSE, RMSE, and R² are computed for validation and test.

### What does the optimization solver do?

SciPy linear programming allocates each appliance's requested run time among allowed hourly slots to minimize the sum of power × allocated time × supplied tariff, subject to per-hour simultaneous-load limits. The UI clearly separates cost shifting from energy reduction: the same runtime has zero modeled kWh savings.

### What are important limitations?

The dataset covers one French household from 2006–2010; it contains no weather, occupancy, appliance state, holidays, or modern tariff data. Model generalization to other households is unknown. Recursive error can compound, tariffs in the scheduler are user assumptions, and the bill calculator omits utility-specific fees and tiering.

### How would you productionize this responsibly?

Collect consented, representative meter data; validate meter units and missingness; add weather and calendar covariates only when available at forecast time; backtest across multiple households and seasonal origins; monitor drift and forecast errors; version data/models; and communicate uncertainty and tariff assumptions to users.

## Truthful resume description

> Developed EnergyPredict AI, a full-stack electricity forecasting prototype using a public single-household UCI dataset. Built a NumPy gradient-descent regressor and compared it with Random Forest, XGBoost, and seasonal-naive baselines using chronological validation/test splits and recursive 24-hour evaluation. Exposed model outputs and energy-cost tools through FastAPI and a React/Recharts dashboard; formulated tariff-based appliance scheduling with SciPy linear programming. Reported measured evaluation results from the generated training artifact and documented dataset, tariff, and generalization limitations.

Do not claim production deployment, generalized household accuracy, verified energy savings, or any result that is not present in the generated evaluation report.
