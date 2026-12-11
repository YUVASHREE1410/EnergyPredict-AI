# Progress Checklist

- [x] Inspect workspace and verify the existing Python virtual environment.
- [x] Download and extract the official UCI household power dataset.
- [x] Create project structure, requirements, and ignore rules.
- [x] Preprocess measured minute-level data into hourly kWh.
- [x] Implement shifted lag/rolling and calendar features with chronological splits.
- [x] Implement NumPy gradient-descent regression, evaluation metrics, and mathematical analysis.
- [x] Implement Random Forest, XGBoost, and seasonal-naive comparison and recursive evaluation.
- [x] Implement FastAPI endpoints, validation, CORS, bill/what-if analysis, and LP scheduling.
- [x] Build React/Vite dashboard pages and API integration.
- [x] Train all candidates; XGBoost won on validation RMSE and saved final/recursive test metrics.
- [x] Run all 9 backend API routes, including validation and infeasible-optimization cases.
- [x] Run 10 focused unit/API and independent math/metric tests; all passed after the causal-imputation fix.
- [x] Build the production React dashboard and exercise all six pages and key forms against the live API.
- [x] Record actual metrics, run instructions, attribution, assumptions, and limitations in project documentation.
- [x] Replace bidirectional time interpolation with causal forward-fill; discard leading missing readings.
- [x] Add a regression test showing a missing value is filled from the prior observation, not a future spike.
- [x] Rebuild hourly data and retrain all model candidates; regenerate `reports/evaluation.json`.
- [x] Update README model comparisons and preprocessing description with the retrained results.

## Latest causal-imputation verification

- The previous preprocessing used `interpolate(method="time", limit_direction="both")`, which could use future observations within a gap. It was replaced with reindexing plus forward-fill; leading unknown readings are discarded, and an all-missing active-power column raises an explicit error.
- The new regression test uses a missing minute before a future power spike and verifies the imputed value equals the preceding reading.
- Reprocessed the real UCI source: 34,589 hourly observations; chronological train/validation/test counts are 24,094 / 5,163 / 5,164. No interpolation from future timestamps is used.
- Retrained Custom Linear Regression, Random Forest, XGBoost, and Seasonal Naive. XGBoost selected by validation RMSE. Test metrics: MAE 0.3171 kWh, MSE 0.21064 kWh², RMSE 0.4590 kWh, R² 0.5741. Recursive 24-hour test RMSE: 0.5847 kWh (215 blocks).
- Automated tests: 10 passed, 0 failed. The saved metrics are in `reports/evaluation.json`; README is updated from that report.
- Frontend/backend servers were not started, restarted, or checked during this follow-up. FastAPI loads artifacts at startup, so any already-running backend process will retain its prior in-memory model until restarted; the fresh test clients verified the newly saved artifacts.

## Earlier live verification (before causal-imputation retraining)

- Verified 2026-12-11 12:25 IST: all 9 Python unit/API/formula tests pass; Vite 6.4.6 production build succeeds.
- Reproduced saved one-step and recursive 24-hour test metrics from the persisted model and chronological data; differences are within floating-point precision.
- All 9 FastAPI routes returned populated dataset/model-based results in live HTTP smoke tests. Bill, what-if, optimization, and recommendation responses were checked.
- Browser smoke-tested all six pages and charts; calculator and optimization forms returned results. The dashboard is open on Overview.
- Frontend source contains no hardcoded forecast or evaluation values; results are loaded from the API. Tariff and appliance defaults are explicitly labeled assumptions.
- Backend is running at `http://127.0.0.1:8000`; frontend is running at `http://127.0.0.1:5173`, as requested.

## GitHub portfolio readiness

- `.gitignore` excludes `.venv`, Node dependencies/build output, environment files, the downloaded raw data/archive, processed CSVs, model binaries, and generated report CSVs. The small JSON evaluation report remains included.
- No obvious credentials were found in the prior source/documentation scan. This is not a substitute for a complete secret scan before publication.
- The local Git repository is initialized on `main`; the prior initial commit is `8d2058e` and was pushed to the configured GitHub origin.
- No code `LICENSE` has been added; MIT remains only a recommendation pending approval.
- No GitHub push or server lifecycle action was performed in the prior leakage-audit follow-up.

## Cloud deployment preparation

- Added Render/Vercel configuration, a production-only pinned requirements file, configurable artifact paths, exact-origin CORS configuration, and a production VITE API URL guard. Localhost is retained only for Vite development.
- Deployment bundle contains the selected model (1.17 MB), derived hourly series (1.06 MB), and evaluation JSON; raw archive/minute dataset is excluded. Artifact copies were SHA-256 verified against their local originals.
- Verified the official UCI dataset page lists CC BY 4.0; deployment attribution records the source, license, and causal-imputation/hourly-aggregation modifications.
- Automated tests: 11 passed, 0 failed. All eight data/calculation API routes plus health returned successfully through TestClient using the exact Render artifact directory. CORS preflight allowed the configured Vercel origin and rejected an unapproved origin.
- Render and Vercel configuration syntax/settings passed local parsing checks. Production Vite builds reject missing and localhost API URLs; a configured HTTPS Render URL builds successfully. The built bundle uses that API URL and contains no localhost API base.
- Local Windows process RSS after model load and a forecast was approximately 166 MiB. Render free tier is 512 MB RAM / 0.1 CPU; deployed Linux usage remains unmeasured. Free tier is suitable to try for a low-traffic demo, with cold-start and resource-monitoring caveats.
- No deployment, commit, or push was performed. Configure the Render service and Vercel project/environment settings after reviewing the deployment steps in `README.md`.
