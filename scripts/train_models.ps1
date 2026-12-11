$ErrorActionPreference = 'Stop'
Set-Location (Split-Path -Parent $PSScriptRoot)
$env:PYTHONPATH = Join-Path (Get-Location) 'src'
& .venv\Scripts\python.exe -m energypredict.cli train
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
