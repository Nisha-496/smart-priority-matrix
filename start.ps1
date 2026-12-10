# Build the website and run the app at http://127.0.0.1:8000
$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot

if (-not (Test-Path backend\.venv)) {
    python -m venv backend\.venv
    backend\.venv\Scripts\python.exe -m pip install -r backend\requirements.txt
}
Set-Location frontend
if (-not (Test-Path node_modules)) { npm install }
npm run build
Set-Location ..\backend
.\.venv\Scripts\python.exe -m uvicorn app.main:app --port 8000
