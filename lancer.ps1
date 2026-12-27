# Cree l'environnement au premier lancement, puis demarre l'application
Set-Location $PSScriptRoot
$py = ".\book translator\Scripts\python.exe"
if (-not (Test-Path $py)) {
    python -m venv "book translator"
}
& $py -m pip install -q -r requirements.txt
if ($LASTEXITCODE -eq 0) { & $py main.py }
