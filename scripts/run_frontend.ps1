$ErrorActionPreference = 'Stop'
Set-Location (Join-Path (Split-Path -Parent $PSScriptRoot) 'frontend')
if (-not (Test-Path 'node_modules')) { throw 'Frontend dependencies are missing. Run npm install in the frontend folder.' }
npm run dev -- --host 127.0.0.1
