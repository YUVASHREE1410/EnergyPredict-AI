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
- `deployment/artifacts/`: minimal hosted-inference bundle (selected model, hourly series, and evaluation JSON); no raw dataset.
- `render.yaml`: Render web service definition.
- `frontend/vercel.json`: Vercel Vite build/output settings.

## Installation and setup (Windows PowerShell)

Requirements: Python (the existing project environment uses Python 3.12), Node.js/npm, and Windows PowerShell. From a fresh clone:

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
cd frontend
npm ci
cd ..
```

The original raw dataset is not included. The small deployment artifact bundle contains only the derived hourly series under UCI's CC BY 4.0 terms with attribution; see [Dataset attribution](#dataset-attribution). For local preprocessing or retraining, download the source directly from the official UCI archive and extract it locally:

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

## Cloud deployment: Vercel + Render

The frontend is a static Vite build on Vercel; the FastAPI service runs on Render. Deployment uses the already-trained selected XGBoost model and the derived hourly series. It does not retrain models or include the raw UCI archive/minute file.

### Deploy the backend to Render

1. Create a Render Web Service from this repository and use the repository root. `render.yaml` defines Python 3.12.10, the `requirements-deploy.txt` build, the Uvicorn start command bound to `0.0.0.0:$PORT`, `/api/health`, the production environment, and the runtime artifact directory.
2. Set `CORS_ORIGINS` in the Render service environment to the exact Vercel production origin, for example `https://your-project.vercel.app`. Add a custom domain only if one is configured. Do not use `*`. Credentials are disabled; the API currently requires only GET and POST.
3. Wait for `/api/health` to report `dataset_loaded` and `model_loaded` as true.

### Deploy the frontend to Vercel

1. Import the repository and set the Vercel project **Root Directory** to `frontend`.
2. Use `npm run build` and `dist` (also declared in `frontend/vercel.json`).
3. Set Vercel's `VITE_API_URL` environment variable for every environment you will deploy (Production, and Preview if using preview deployments) to the Render API base URL including `/api`, e.g. `https://your-service.onrender.com/api`, then redeploy. Production builds reject missing, non-HTTPS, and localhost API URLs; localhost remains only as the local-development fallback.
4. Once Vercel assigns the production origin, add that exact origin to Render's `CORS_ORIGINS`. If the origin changes, update CORS and redeploy/restart the backend. Preview deployment origins must also be explicitly listed before those previews can call the API; do not allow all `*.vercel.app` origins.

The deployed frontend preserves the six existing pages; only the API base URL is environment-configured. `requirements-deploy.txt` pins the installed runtime versions used to load the serialized model and omits the test-only HTTP client. Render's free service currently has 512 MB RAM and 0.1 CPU, sleeps after 15 minutes without traffic, may take about a minute to wake, and has an ephemeral filesystem. The model/data bundle is approximately 2.23 MB. The local Windows process used about 166 MiB RSS after loading the model and serving a forecast through `TestClient`; this is not a Render Linux benchmark. Free hosting is plausible for this demo, but monitor deploy logs and memory/health after first deploy. No paid plan is required or selected by this configuration.

## Dataset attribution

Hebrail, G. and Berard, A. (2006). **Individual household electric power consumption**. UCI Machine Learning Repository. DOI: [10.24432/C58K54](https://doi.org/10.24432/C58K54). Official dataset page: <https://archive.ics.uci.edu/dataset/235/individual+household+electric+power+consumption>. Official archive: <https://archive.ics.uci.edu/static/public/235/individual+household+electric+power+consumption.zip>. The UCI page lists the dataset under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Adaptation and attribution details for the deployed hourly series are in [`deployment/DATASET_ATTRIBUTION.md`](deployment/DATASET_ATTRIBUTION.md). The raw dataset is not included in the repository or deployment bundle.

The public dataset covers one household in France from December 2006 to November 2010. It is not representative of all households or current electricity tariffs. This project is for demonstration and research, not a utility-grade forecast or billing instrument.

## Verified tests and known limitations

Latest Python automated test run after the deployment configuration changes: **11 passed, 0 failed**. The frontend production build passed with a valid HTTPS API base URL; builds without `VITE_API_URL` or with a localhost URL are rejected. Run tests/build locally:

```powershell
$env:PYTHONPATH = (Join-Path (Get-Location) 'src')
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
cd frontend
$env:VITE_API_URL = "https://your-service.onrender.com/api"
npm run build
```

The model is trained on one historical household; holidays, weather, occupancy, appliance-level loads, and current tariffs are not available. Long recursive horizons can accumulate error. Linear-programming schedules permit fractional hour allocation and do not enforce appliance-specific contiguous run periods or startup constraints. Flat bill calculations are simplified.

## License

No code license has been applied yet. **MIT is recommended** for a straightforward permissive portfolio license, pending the project owner's approval. The UCI data has its separate CC BY 4.0 license and is attributed above; only the derived hourly series is bundled for deployment, not the original raw archive.
