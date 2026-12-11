# EnergyPredict AI

An end-to-end electricity consumption forecasting and optimization project using the real UCI Individual household electric power consumption dataset. The application includes a FastAPI service, a Vite/React dashboard, chronological model evaluation, and an LP-based appliance scheduler.

## Features

- Responsive dashboard with overview, historical consumption, 24-hour forecasts, mathematical analysis, model comparison, bill estimates, and energy optimization.
- Hourly kWh forecasting from minute-level active-power measurements, with lagged and shifted rolling features.
- Validation-based comparison of custom gradient-descent linear regression, Random Forest, XGBoost, and a seasonal-naive baseline.
- One-step and recursive 24-hour evaluation using chronological train/validation/test periods.
- INR bill estimates, appliance energy what-if calculations, recommendations, and tariff-based appliance scheduling.
- FastAPI REST API with request validation, CORS, and interactive OpenAPI documentation.

## Technology stack

- **Data and ML:** Python, NumPy, pandas, scikit-learn, XGBoost, SciPy, joblib.
- **Backend:** FastAPI, Pydantic, Uvicorn.
- **Frontend:** React, Vite, Axios, Recharts, Lucide React.
- **Tests:** Python `unittest` and FastAPI `TestClient`; Vite production build.

## Architecture

- `data/raw/`: downloaded UCI archive and extracted source text file.
- `data/processed/hourly_consumption.csv`: hourly kWh derived from minute-level active power readings.
- `src/energypredict/data.py`: chunked data ingestion, causal missing-value imputation, hourly aggregation, and leakage-aware features.
- `src/energypredict/training.py`: chronological train/validation/test evaluation and recursive 24-hour test.
- `src/energypredict/api.py`: validated FastAPI endpoints.
- `src/energypredict/optimization.py`: tariff-cost scheduling formulated as a SciPy linear program.
- `models/`: fitted candidate models and selected model artifacts.
- `reports/evaluation.json`: actual validation/test metrics, split boundaries, and training metadata.
- `frontend/`: responsive React dashboard, Recharts visualizations, and API client.

## Installation and setup (Windows PowerShell)

Requirements: Python (the existing project environment uses Python 3.12), Node.js/npm, and Windows PowerShell. From a fresh clone:

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
cd frontend
npm ci
cd ..
```

The dataset is **not included or redistributed by this project**. Download it directly from the official UCI archive and extract it locally:

```powershell
New-Item -ItemType Directory -Force data\raw | Out-Null
Invoke-WebRequest `
  -Uri "https://archive.ics.uci.edu/static/public/235/individual+household+electric+power+consumption.zip" `
  -OutFile "data\raw\individual-household-electric-power-consumption.zip"
Expand-Archive `
  -Path "data\raw\individual-household-electric-power-consumption.zip" `
  -DestinationPath "data\raw" -Force
```

The archive and extracted source file are excluded by `.gitignore`; download and extract them again when setting up a fresh clone.

Build hourly data and train/evaluate all candidates:

```powershell
.\scripts\preprocess_data.ps1
.\scripts\train_models.ps1
```

Training regenerates `models/` and `reports/` artifacts. To re-aggregate the source text and train in one command:

```powershell
$env:PYTHONPATH = (Join-Path (Get-Location) 'src')
.\.venv\Scripts\python.exe -m energypredict.cli train --rebuild-data
```

Start the backend and frontend in separate PowerShell terminals:

```powershell
.\scripts\run_backend.ps1
.\scripts\run_frontend.ps1
```

Or launch both terminals with `.\scripts\start_all.ps1`. The dashboard is at <http://127.0.0.1:5173>; API documentation is at <http://127.0.0.1:8000/docs>. Backend API URLs are `/api/health`, `/api/historical`, `/api/forecast`, `/api/math`, `/api/models`, `/api/bill`, `/api/what-if`, `/api/optimization`, and `/api/recommendations`.

## Data processing and leakage controls

The source contains minute-level `Global_active_power` measurements in kW. The downloaded file has 25,979 missing readings (1.2518%); missing values and any absent minute timestamps are filled using the most recent prior observed power (`ffill`). Leading unknown readings before the first valid measurement are dropped, never back-filled from a future reading. The hourly energy target is `sum(minute kW) / 60`, in kWh. This assumes one-minute sample spacing.

The model features comprise lagged hourly demand (1, 2, 3, 24, 48, and 168 hours), 24/168-hour rolling means shifted by one hour, and cyclic hour-of-day, weekday, and month features. The shift ensures a target hour is excluded from all rolling and lag features. Rows are split chronologically 70% train, 15% validation, 15% test. Validation selects the model; the selected model is refit on train+validation and scored once on the final test period.

The 24-step evaluation uses non-overlapping forecast blocks in the held-out period. Every block starts with up to 168 hours of observed history available before the origin; within the block, each predicted hour is fed back to create subsequent features. Future block targets are never features. At live forecast time, the same recursion begins at the final observed dataset hour.

## Mathematical methods

- Mean: `x̄ = (1/n) Σxᵢ`; median is the 50th percentile.
- Sample variance: `s² = Σ(xᵢ − x̄)² / (n − 1)`; sample standard deviation: `s = √s²`.
- Pearson correlation: `rₓᵧ = cov(x,y) / (sₓsᵧ)`.
- Matrix operations: the analysis constructs `X`, evaluates the Gram matrix `XᵀX`, rank, and NumPy least-squares coefficients for hourly demand using the previous hour/day.
- Multiple linear regression from scratch: `ŷ = Xβ`; features are standardized with NumPy-compatible transformations and parameters are learned using batch gradient descent.
- Mean squared error: `MSE = (1/n) Σ(yᵢ − ŷᵢ)²`.
- Partial derivative: `∂MSE/∂β = (2/n)Xᵀ(Xβ − y)`; gradient update `β ← β − η∇βMSE`.
- Moving averages use shifted 24/168-hour predictors and a seven-day rolling average of daily energy for analysis.
- Linear programming uses `scipy.optimize.linprog` to allocate appliance run-hours across allowed hourly slots while respecting a user-supplied simultaneous power limit and minimizing tariff-weighted cost.

## Model results

This workspace's trained run selected **XGBoost** by validation RMSE. The figures below are actual results from `reports/evaluation.json`; one-step metrics are for kWh per hour, and R² is unitless.

| Candidate | Validation MAE | Validation MSE | Validation RMSE | Validation R² | Test MAE | Test MSE | Test RMSE | Test R² |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Custom linear regression | 0.4154 | 0.33889 | 0.5821 | 0.5665 | 0.3468 | 0.24409 | 0.4941 | 0.5064 |
| Random forest | 0.3707 | 0.29059 | 0.5391 | 0.6283 | 0.3207 | 0.21542 | 0.4641 | 0.5644 |
| XGBoost | 0.3683 | 0.28427 | 0.5332 | 0.6364 | 0.3171 | 0.21064 | 0.4590 | 0.5741 |
| Seasonal naive | 0.6620 | 0.90863 | 0.9532 | -0.1622 | 0.4969 | 0.56059 | 0.7487 | -0.1336 |

Selected XGBoost 24-step recursive test results: **MAE 0.4434 kWh, MSE 0.34190 kWh², RMSE 0.5847 kWh, R² 0.3087**, across 215 chronological 24-hour test blocks (5,160 predictions). The one-step test contains 5,164 hourly rows. Data range: 2006-12-16 17:00 through 2010-11-26 21:00; training ends 2009-09-22 14:00, validation ends 2010-04-25 17:00, and test runs 2010-04-25 18:00 to 2010-11-26 21:00. Training took 51.33 seconds in this environment.

Training writes all metrics, sample counts, chronological boundaries, and training time to `reports/evaluation.json`; the dashboard reads these saved API results at runtime rather than embedding them.

## Optimization assumptions

Bill estimates apply a user-entered flat INR/kWh rate and optional fixed charges; utility taxes, slabs, demand charges, and subsidies are excluded. The appliance what-if calculation uses `E = P(W)/1000 × hours`; its cost estimate applies the entered flat tariff. If a baseline is not supplied, the API reports the measured average daily consumption over the latest 30 days in the dataset.

The scheduler accepts 24 hourly prices and schedules divisible run-time across hourly slots, bounded to at most one allocated hour per appliance per slot. Dashboard defaults are illustrative assumed tariffs (₹6/kWh off-peak and ₹10/kWh from 18:00–21:59), not measured market rates. Estimated cost savings compare the optimized schedule with an assumed high-tariff reference allocation under the same load limit; this is not a measured household schedule or guaranteed bill reduction. Scheduling the same appliance run-time does not save energy; the API explicitly reports zero kWh savings and separately estimates cost savings under the supplied tariffs.

## Dataset attribution

Hebrail, G. and Berard, A. (2006). **Individual household electric power consumption**. UCI Machine Learning Repository. DOI: [10.24432/C58K54](https://doi.org/10.24432/C58K54). Official archive: <https://archive.ics.uci.edu/static/public/235/individual+household+electric+power+consumption.zip>.

The public dataset covers one household in France from December 2006 to November 2010. It is not representative of all households or current electricity tariffs. This project is for demonstration and research, not a utility-grade forecast or billing instrument.

## Verified tests and known limitations

Latest Python automated test run after the causal-imputation correction: **10 passed, 0 failed**. The production frontend build also passed during the earlier live verification; frontend source has not changed since. Run the tests and build locally:

```powershell
$env:PYTHONPATH = (Join-Path (Get-Location) 'src')
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
cd frontend
npm run build
```

The model is trained on one historical household; holidays, weather, occupancy, appliance-level loads, and current tariffs are not available. Long recursive horizons can accumulate error. Linear-programming schedules permit fractional hour allocation and do not enforce appliance-specific contiguous run periods or startup constraints. Flat bill calculations are simplified.

## License

No code license has been applied yet. **MIT is recommended** for a straightforward permissive portfolio license, pending the project owner's approval. The UCI dataset has separate terms and is not included in this repository; consult the UCI dataset page before any redistribution.
