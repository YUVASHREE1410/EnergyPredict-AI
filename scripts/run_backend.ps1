$ErrorActionPreference = 'Stop'
Set-Location (Split-Path -Parent $PSScriptRoot)
if (-not (Test-Path 'models\selected_model.joblib') -or -not (Test-Path 'reports\evaluation.json')) {
    throw 'Trained artifacts are missing. Run .\scripts\train_models.ps1 first.'
}
$env:PYTHONPATH = Join-Path (Get-Location) 'src'
& .venv\Scripts\python.exe -m uvicorn energypredict.api:app --host 127.0.0.1 --port 8000
