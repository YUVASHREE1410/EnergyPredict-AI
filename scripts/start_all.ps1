$ErrorActionPreference = 'Stop'
Set-Location (Split-Path -Parent $PSScriptRoot)
if (-not (Test-Path 'models\selected_model.joblib') -or -not (Test-Path 'reports\evaluation.json')) {
    throw 'Trained artifacts are missing. First run .\scripts\train_models.ps1.'
}
$backendScript = "`"$PSScriptRoot\run_backend.ps1`""
$frontendScript = "`"$PSScriptRoot\run_frontend.ps1`""
Start-Process -FilePath 'powershell.exe' -ArgumentList @('-NoExit', '-ExecutionPolicy', 'Bypass', '-File', $backendScript)
Start-Process -FilePath 'powershell.exe' -ArgumentList @('-NoExit', '-ExecutionPolicy', 'Bypass', '-File', $frontendScript)
Write-Output 'Backend and frontend terminals started. Open http://127.0.0.1:5173 after both are ready.'
